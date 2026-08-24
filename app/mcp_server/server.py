from __future__ import annotations

import json
import sys

from mcp.server import MCPServer

from app.mcp_server.repo_service import (
    MCPRepositoryError,
    MCPRepositoryService,
)


# ---------------------------------------------------------------------------
# Repository configuration
# ---------------------------------------------------------------------------

_repository_service: MCPRepositoryService | None = None


def configure_repository(
    repository_path: str,
) -> None:
    """
    Configure the repository exposed by this MCP server.

    The repository path is supplied when the MCP
    server process starts. No environment variable
    is required.
    """

    global _repository_service

    _repository_service = MCPRepositoryService(
        repository_path=repository_path
    )


def get_repository_service() -> MCPRepositoryService:
    """Return the configured repository service."""

    if _repository_service is None:
        raise MCPRepositoryError(
            "Repository has not been configured."
        )

    return _repository_service


# ---------------------------------------------------------------------------
# MCP Server
# ---------------------------------------------------------------------------

mcp = MCPServer(
    name="github-issue-repository",
    version="0.1.0",
    instructions=(
        "Read-only MCP server for inspecting "
        "a local source-code repository. "
        "The server cannot modify repository files."
    ),
)


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------

@mcp.resource(
    "repo://project/tree",
    mime_type="application/json",
)
def repository_tree() -> str:
    """Return the repository file tree."""

    service = get_repository_service()

    files = service.list_files(
        path=".",
        max_files=500,
    )

    return json.dumps(
        {
            "files": files,
            "count": len(files),
        },
        ensure_ascii=False,
        indent=2,
    )


@mcp.resource(
    "repo://project/file/{path}",
    mime_type="text/plain",
)
def repository_file(
    path: str,
) -> str:
    """Read one repository file."""

    service = get_repository_service()

    return service.read_file(
        path=path
    )


@mcp.resource(
    "repo://project/info",
    mime_type="application/json",
)
def repository_info() -> str:
    """Return basic repository information."""

    service = get_repository_service()

    return json.dumps(
        service.get_repository_info(),
        ensure_ascii=False,
        indent=2,
    )


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def search_code(
    keyword: str,
    max_results: int = 50,
) -> list[dict[str, object]]:
    """Search repository source code."""

    service = get_repository_service()

    max_results = max(
        1,
        min(max_results, 200),
    )

    return service.search_code(
        keyword=keyword,
        max_results=max_results,
    )


@mcp.tool()
def list_files(
    path: str = ".",
    max_files: int = 200,
) -> list[str]:
    """List repository files."""

    service = get_repository_service()

    max_files = max(
        1,
        min(max_files, 1000),
    )

    return service.list_files(
        path=path,
        max_files=max_files,
    )


@mcp.tool()
def read_file(
    path: str,
) -> str:
    """Read one repository file."""

    service = get_repository_service()

    return service.read_file(
        path=path
    )


@mcp.tool()
def get_git_diff() -> str:
    """Return the repository Git diff."""

    service = get_repository_service()

    return service.get_git_diff()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run_server(
    repository_path: str,
) -> None:
    """Configure repository and start MCP server."""

    configure_repository(
        repository_path
    )

    mcp.run()


def main() -> None:
    """CLI entry point."""

    if len(sys.argv) != 2:
        print(
            "Usage: python run_mcp_server.py "
            "<repository_path>",
            file=sys.stderr,
        )

        raise SystemExit(1)

    repository_path = sys.argv[1]

    try:
        run_server(
            repository_path
        )

    except MCPRepositoryError as exc:
        print(
            f"MCP repository error: {exc}",
            file=sys.stderr,
        )

        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
