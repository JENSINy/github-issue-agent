from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import Tool


class MCPClientError(Exception):
    """Raised when repository MCP communication fails."""


class MCPRepositoryClient:
    """
    Persistent repository MCP client.

    One MCP server subprocess is created for one client lifecycle.
    Multiple repository tool calls reuse the same connection.

    Repository tool definitions are discovered dynamically from the
    MCP server instead of being duplicated in the Agent layer.
    """

    def __init__(
        self,
        repository_path: str,
    ) -> None:
        self.repository_path = str(
            Path(repository_path).resolve()
        )

        self.project_root = (
            Path(__file__).resolve().parents[2]
        )

        self.server_script = (
            self.project_root
            / "run_mcp_server.py"
        )

        if not self.server_script.exists():
            raise MCPClientError(
                "MCP server entry point not found: "
                f"{self.server_script}"
            )

        self._client: Client | None = None

    def _create_transport(self):
        """
        Create the stdio transport used to start
        the repository MCP server subprocess.
        """

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[
                str(self.server_script),
                self.repository_path,
            ],
            cwd=str(self.project_root),
        )

        return stdio_client(server_params)

    async def connect(self) -> None:
        """
        Start the MCP server subprocess and connect to it.
        """

        if self._client is not None:
            return

        client = Client(
            self._create_transport()
        )

        try:
            await client.__aenter__()

        except Exception as exc:
            raise MCPClientError(
                "Unable to connect to repository MCP server: "
                f"{exc}"
            ) from exc

        self._client = client

    async def close(self) -> None:
        """
        Close the MCP client and terminate
        the stdio server subprocess.
        """

        if self._client is None:
            return

        client = self._client
        self._client = None

        try:
            await client.__aexit__(
                None,
                None,
                None,
            )

        except Exception as exc:
            raise MCPClientError(
                f"Unable to close MCP client: {exc}"
            ) from exc

    def _require_client(self) -> Client:
        """
        Return the connected MCP client.
        """

        if self._client is None:
            raise MCPClientError(
                "MCP client is not connected."
            )

        return self._client

    async def list_tools(self) -> list[Tool]:
        """
        Discover every tool exposed by the MCP server.

        MCP tool listing is paginated, so drain all pages instead of
        assuming the first tools/list response contains every tool.
        """

        client = self._require_client()

        tools: list[Tool] = []
        cursor: str | None = None

        try:
            while True:
                result = await client.list_tools(
                    cursor=cursor
                )

                tools.extend(result.tools)

                if result.next_cursor is None:
                    break

                cursor = result.next_cursor

        except Exception as exc:
            raise MCPClientError(
                "Unable to list repository MCP tools: "
                f"{exc}"
            ) from exc

        return tools

    async def get_openai_tool_definitions(
        self,
    ) -> list[dict[str, Any]]:
        """
        Convert MCP Tool metadata into the function-tool shape
        accepted by OpenAI-compatible Chat Completions APIs.

        The source of truth remains the MCP server's @mcp.tool()
        declaration and generated input schema.
        """

        tools = await self.list_tools()

        definitions: list[dict[str, Any]] = []

        for tool in tools:
            definitions.append(
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": (
                            tool.description or ""
                        ),
                        "parameters": (
                            tool.input_schema
                        ),
                    },
                }
            )

        return definitions

    async def get_tool_names(
        self,
    ) -> set[str]:
        """
        Return names of tools currently exposed by the MCP server.
        """

        tools = await self.list_tools()

        return {
            tool.name
            for tool in tools
        }

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> Any:
        """
        Call any MCP repository tool dynamically.

        No per-tool Python wrapper is required. The MCP server owns
        both the tool schema and the implementation.
        """

        client = self._require_client()

        try:
            result = await client.call_tool(
                tool_name,
                arguments or {},
            )

        except Exception as exc:
            raise MCPClientError(
                f"MCP tool '{tool_name}' failed: {exc}"
            ) from exc

        if result.is_error:
            message = self._extract_error_text(
                result.content
            )

            raise MCPClientError(
                f"MCP tool '{tool_name}' returned an error"
                + (
                    f": {message}"
                    if message
                    else ""
                )
            )

        if result.structured_content is not None:
            return self._unwrap_result(
                result.structured_content
            )

        if not result.content:
            return None

        text_parts: list[str] = []

        for item in result.content:
            text = getattr(
                item,
                "text",
                None,
            )

            if text is not None:
                text_parts.append(text)

        if not text_parts:
            return None

        text = "\n".join(text_parts)

        return self._decode_text_result(text)

    @staticmethod
    def _unwrap_result(
        value: Any,
    ) -> Any:
        """
        MCP structured output generated from simple Python return
        values may use {"result": ...}. Hide that transport wrapper
        from the Agent.
        """

        if (
            isinstance(value, dict)
            and set(value.keys()) == {"result"}
        ):
            return value["result"]

        return value

    @staticmethod
    def _decode_text_result(
        text: str,
    ) -> Any:
        """
        Decode JSON text when the MCP result is textual.
        """

        stripped = text.strip()

        if not stripped:
            return ""

        try:
            decoded = json.loads(stripped)

        except json.JSONDecodeError:
            return text

        return MCPRepositoryClient._unwrap_result(
            decoded
        )

    @staticmethod
    def _extract_error_text(
        content: Any,
    ) -> str:
        """
        Extract readable text from an MCP error result.
        """

        if not content:
            return ""

        parts: list[str] = []

        for item in content:
            text = getattr(
                item,
                "text",
                None,
            )

            if text:
                parts.append(text)

        return "\n".join(parts)
