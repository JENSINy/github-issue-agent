from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import anyio
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPClientError(Exception):
    """Raised when repository MCP communication fails."""


class MCPRepositoryClient:
    """
    Persistent repository MCP client.

    One MCP server subprocess is created for one client lifecycle.
    Multiple repository tool calls reuse the same connection.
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
                f"MCP server entry point not found: "
                f"{self.server_script}"
            )

        self._client: Client | None = None
        self._client_context = None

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
            cwd=str(
                self.project_root
            ),
        )

        return stdio_client(
            server_params
        )

    async def connect(self) -> None:
        """
        Start the MCP server subprocess and connect to it.
        """

        if self._client is not None:
            return

        transport = (
            self._create_transport()
        )

        self._client = Client(
            transport
        )

        self._client_context = self._client.__aenter__

        try:
            await self._client.__aenter__()

        except Exception as exc:
            self._client = None
            self._client_context = None

            raise MCPClientError(
                f"Unable to connect to repository MCP server: "
                f"{exc}"
            ) from exc

    async def close(self) -> None:
        """
        Close the MCP client and terminate
        the stdio server subprocess.
        """

        if self._client is None:
            return

        client = self._client

        self._client = None
        self._client_context = None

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

    def _require_client(
        self,
    ) -> Client:
        """
        Return the connected client.
        """

        if self._client is None:
            raise MCPClientError(
                "MCP client is not connected."
            )

        return self._client

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> Any:
        """
        Call one MCP tool using the existing connection.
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

        if getattr(
            result,
            "is_error",
            False,
        ):
            raise MCPClientError(
                f"MCP tool returned an error: "
                f"{tool_name}"
            )

        structured_content = getattr(
            result,
            "structured_content",
            None,
        )

        if structured_content is not None:
            return structured_content

        content = getattr(
            result,
            "content",
            None,
        )

        if not content:
            return None

        text_parts: list[str] = []

        for item in content:
            text = getattr(
                item,
                "text",
                None,
            )

            if text is not None:
                text_parts.append(
                    text
                )

        if not text_parts:
            return None

        text = "\n".join(
            text_parts
        )

        return self._decode_text_result(
            text
        )

    @staticmethod
    def _decode_text_result(
        text: str,
    ) -> Any:
        """
        Decode JSON-looking text when possible.
        """

        stripped = text.strip()

        if not stripped:
            return ""

        try:
            return json.loads(
                stripped
            )

        except json.JSONDecodeError:
            return text

    async def list_files(
        self,
        path: str = ".",
    ) -> list[str]:
        """List repository files through MCP."""

        result = await self.call_tool(
            "list_files",
            {
                "path": path,
                "max_files": 500,
            },
        )

        if isinstance(
            result,
            dict,
        ):
            possible_result = result.get(
                "result"
            )

            if isinstance(
                possible_result,
                list,
            ):
                result = possible_result

        if not isinstance(
            result,
            list,
        ):
            raise MCPClientError(
                "Unexpected list_files result."
            )

        return [
            str(item)
            for item in result
        ]

    async def read_file(
        self,
        path: str,
    ) -> str:
        """Read one repository file through MCP."""

        result = await self.call_tool(
            "read_file",
            {
                "path": path
            },
        )

        if isinstance(
            result,
            str,
        ):
            return result

        if isinstance(
            result,
            dict,
        ):
            possible_result = result.get(
                "result"
            )

            if isinstance(
                possible_result,
                str,
            ):
                return possible_result

        return json.dumps(
            result,
            ensure_ascii=False,
            default=str,
        )

    async def search_code(
        self,
        keyword: str,
    ) -> list[dict[str, object]]:
        """Search repository code through MCP."""

        result = await self.call_tool(
            "search_code",
            {
                "keyword": keyword,
                "max_results": 50,
            },
        )

        if isinstance(
            result,
            dict,
        ):
            possible_result = result.get(
                "result"
            )

            if isinstance(
                possible_result,
                list,
            ):
                result = possible_result

        if not isinstance(
            result,
            list,
        ):
            raise MCPClientError(
                "Unexpected search_code result."
            )

        return [
            item
            for item in result
            if isinstance(
                item,
                dict,
            )
        ]

    async def get_git_diff(
        self,
    ) -> str:
        """Read Git diff through MCP."""

        result = await self.call_tool(
            "get_git_diff"
        )

        if isinstance(
            result,
            str,
        ):
            return result

        if isinstance(
            result,
            dict,
        ):
            possible_result = result.get(
                "result"
            )

            if isinstance(
                possible_result,
                str,
            ):
                return possible_result

        return json.dumps(
            result,
            ensure_ascii=False,
            default=str,
        )
