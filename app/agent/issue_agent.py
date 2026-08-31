from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from app.agent.prompts import (
    ISSUE_ANALYSIS_SYSTEM_PROMPT,
    STRUCTURED_REPORT_PROMPT,
)
from app.agent.tool_executor import ToolExecutor
from app.mcp_client.repo_client import (
    MCPRepositoryClient,
)
from app.models.agent import AgentTrace
from app.models.analysis import AnalysisReport
from app.services.deepseek_service import DeepSeekService


class AgentExecutionError(Exception):
    """Raised when the Agent cannot complete execution."""


class IssueAnalysisAgent:
    """
    Analyze GitHub Issues using DeepSeek,
    GitHub tools, and repository MCP tools.

    Repository function schemas are discovered directly from MCP.
    """

    def __init__(
        self,
        llm_service: DeepSeekService,
        tool_executor: ToolExecutor,
        repo_client: MCPRepositoryClient,
        local_tool_definitions: (
            list[dict[str, Any]] | None
        ) = None,
        max_steps: int = 15,
    ) -> None:
        self.llm_service = llm_service
        self.tool_executor = tool_executor
        self.repo_client = repo_client

        self.local_tool_definitions = (
            local_tool_definitions or []
        )

        self.max_steps = max_steps

        self.traces: list[AgentTrace] = []

    async def analyze(
        self,
        user_request: str,
    ) -> AnalysisReport:
        """
        Analyze an Issue.

        One MCP connection is opened at the beginning and reused until
        analysis completes. Repository tools are discovered after the
        connection has been established.
        """

        self.traces = []

        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    ISSUE_ANALYSIS_SYSTEM_PROMPT
                ),
            },
            {
                "role": "user",
                "content": user_request,
            },
        ]

        try:
            await self.repo_client.connect()

            tool_definitions = (
                await self._build_tool_definitions()
            )

            await self.tool_executor.initialize()

            for step in range(
                1,
                self.max_steps + 1,
            ):
                assistant_message = (
                    self.llm_service.chat(
                        messages=messages,
                        tools=tool_definitions,
                    )
                )

                messages.append(
                    assistant_message.model_dump(
                        exclude_none=True
                    )
                )

                tool_calls = (
                    assistant_message.tool_calls
                )

                if not tool_calls:
                    return self._generate_final_report(
                        messages
                    )

                for tool_call in tool_calls:
                    await self._execute_tool_call(
                        step=step,
                        tool_call=tool_call,
                        messages=messages,
                    )

            raise AgentExecutionError(
                "Agent exceeded maximum steps: "
                f"{self.max_steps}"
            )

        finally:
            await self.repo_client.close()

    async def _build_tool_definitions(
        self,
    ) -> list[dict[str, Any]]:
        """
        Combine dynamically discovered MCP tools with local tools.
        """

        repository_tools = (
            await self.repo_client
            .get_openai_tool_definitions()
        )

        return [
            *repository_tools,
            *self.local_tool_definitions,
        ]

    async def _execute_tool_call(
        self,
        step: int,
        tool_call: Any,
        messages: list[dict[str, Any]],
    ) -> None:
        """
        Execute one tool call returned by the model.
        """

        tool_name = (
            tool_call.function.name
        )

        try:
            arguments = json.loads(
                tool_call.function.arguments
            )

        except json.JSONDecodeError as exc:
            raise AgentExecutionError(
                "Invalid arguments returned "
                f"for tool '{tool_name}'."
            ) from exc

        if not isinstance(arguments, dict):
            raise AgentExecutionError(
                "Tool arguments must be a JSON object "
                f"for tool '{tool_name}'."
            )

        result = await self.tool_executor.execute(
            tool_name=tool_name,
            arguments=arguments,
        )

        self.traces.append(
            AgentTrace(
                step=step,
                tool_name=tool_name,
                arguments=arguments,
                result=result,
            )
        )

        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(
                    result,
                    ensure_ascii=False,
                    default=str,
                ),
            }
        )

    def _generate_final_report(
            self,
            messages: list[dict[str, Any]],
    ) -> AnalysisReport:
        """
        Generate the final structured report.

        DeepSeek JSON Output may occasionally return
        empty content, so retry the final formatting
        request once.
        """

        report_messages = list(messages)

        report_messages.append(
            {
                "role": "user",
                "content": STRUCTURED_REPORT_PROMPT,
            }
        )

        max_attempts = 2

        for attempt in range(
                1,
                max_attempts + 1,
        ):
            final_message = self.llm_service.chat(
                messages=report_messages,
                tools=None,
                json_output=True,
            )

            content = final_message.content

            if content and content.strip():
                return self._parse_report(content)

            if attempt < max_attempts:
                report_messages.append(
                    {
                        "role": "user",
                        "content": (
                            "The previous response was empty. "
                            "Return the complete final report "
                            "as one valid JSON object only."
                        ),
                    }
                )

        raise AgentExecutionError(
            "Agent returned an empty final response "
            "after retrying."
        )

    def _parse_report(
        self,
        content: str | None,
    ) -> AnalysisReport:
        """
        Parse the JSON response directly with Pydantic.

        DeepSeek JSON Output already guarantees that the response is
        JSON, so there is no need to scan arbitrary model text looking
        for the first decodable `{...}` object.
        """

        if not content:
            raise AgentExecutionError(
                "Agent returned an empty "
                "final response."
            )

        try:
            return AnalysisReport.model_validate_json(
                content
            )

        except ValidationError as exc:
            raise AgentExecutionError(
                "Agent returned JSON but it did "
                "not match AnalysisReport.\n\n"
                f"Validation error:\n{exc}\n\n"
                f"Raw response:\n{content}"
            ) from exc
