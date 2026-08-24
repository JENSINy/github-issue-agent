from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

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

    Repository tools use MCP.

    GitHub Issue reading remains a normal
    synchronous Python tool.
    """

    def __init__(
        self,
        repo_client: MCPRepositoryClient,
        github_tools: GitHubTools | None = None,
    ) -> None:
        self.repo_client = repo_client
        self.github_tools = github_tools

        self._repo_tools: dict[
            str,
            Callable[..., Awaitable[Any]],
        ] = {
            "list_files": (
                self.repo_client.list_files
            ),
            "read_file": (
                self.repo_client.read_file
            ),
            "search_code": (
                self.repo_client.search_code
            ),
            "get_git_diff": (
                self.repo_client.get_git_diff
            ),
        }

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """
        Execute one Agent tool.
        """

        repo_tool = self._repo_tools.get(
            tool_name
        )

        if repo_tool is not None:
            try:
                return await repo_tool(
                    **arguments
                )

            except MCPClientError as exc:
                raise ToolExecutionError(
                    f"MCP tool '{tool_name}' failed: "
                    f"{exc}"
                ) from exc

            except TypeError as exc:
                raise ToolExecutionError(
                    f"Invalid arguments for tool "
                    f"'{tool_name}': {arguments}"
                ) from exc

        if (
            tool_name == "read_issue"
            and self.github_tools is not None
        ):
            try:
                return self.github_tools.read_issue(
                    **arguments
                )

            except TypeError as exc:
                raise ToolExecutionError(
                    f"Invalid arguments for tool "
                    f"'read_issue': {arguments}"
                ) from exc

            except Exception as exc:
                raise ToolExecutionError(
                    f"GitHub tool failed: {exc}"
                ) from exc

        raise ToolExecutionError(
            f"Unknown tool: {tool_name}"
        )
