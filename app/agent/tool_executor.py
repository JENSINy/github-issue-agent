from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from app.agent.tool_definitions import (
    ReadIssueArguments,
)
from app.mcp_client.repo_client import (
    MCPClientError,
    MCPRepositoryClient,
)
from app.tools.github_tools import GitHubTools


class ToolExecutionError(Exception):
    """Raised when an Agent tool cannot be executed."""


class ToolExecutor:
    """
    Execute Agent tools.

    Repository tools are discovered and executed dynamically through
    MCP. Local application tools, such as GitHub Issue access, remain
    normal Python tools.
    """

    def __init__(
        self,
        repo_client: MCPRepositoryClient,
        github_tools: GitHubTools | None = None,
    ) -> None:
        self.repo_client = repo_client
        self.github_tools = github_tools

        self._repo_tool_names: set[str] = set()

    async def initialize(self) -> None:
        """
        Discover the currently available repository MCP tools.

        This must be called after MCPRepositoryClient.connect().
        """

        self._repo_tool_names = (
            await self.repo_client.get_tool_names()
        )

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """
        Execute one Agent tool.
        """

        if tool_name in self._repo_tool_names:
            return await self._execute_repo_tool(
                tool_name=tool_name,
                arguments=arguments,
            )

        if tool_name == "read_issue":
            return self._execute_read_issue(
                arguments=arguments
            )

        raise ToolExecutionError(
            f"Unknown tool: {tool_name}"
        )

    async def _execute_repo_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """
        Execute one dynamically discovered MCP tool.
        """

        try:
            return await self.repo_client.call_tool(
                tool_name=tool_name,
                arguments=arguments,
            )

        except MCPClientError as exc:
            raise ToolExecutionError(
                f"MCP tool '{tool_name}' failed: {exc}"
            ) from exc

    def _execute_read_issue(
        self,
        arguments: dict[str, Any],
    ) -> Any:
        """
        Execute the local GitHub read_issue tool.
        """

        if self.github_tools is None:
            raise ToolExecutionError(
                "GitHub Issue access is not configured."
            )

        try:
            parsed_arguments = (
                ReadIssueArguments.model_validate(
                    arguments
                )
            )

        except ValidationError as exc:
            raise ToolExecutionError(
                "Invalid arguments for tool "
                f"'read_issue': {arguments}"
            ) from exc

        try:
            return self.github_tools.read_issue(
                issue_number=(
                    parsed_arguments.issue_number
                )
            )

        except Exception as exc:
            raise ToolExecutionError(
                f"GitHub tool failed: {exc}"
            ) from exc
