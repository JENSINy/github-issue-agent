from __future__ import annotations

import pytest

from app.mcp_client.repo_client import (
    MCPRepositoryClient,
)


@pytest.mark.asyncio
async def test_real_mcp_server_exposes_repository_tools(
    tmp_path,
):
    """
    Start the actual repository MCP server through
    stdio and verify tool discovery end-to-end.
    """

    (
        tmp_path
        / "example.py"
    ).write_text(
        "print('hello')\n",
        encoding="utf-8",
    )

    client = MCPRepositoryClient(
        repository_path=str(tmp_path)
    )

    try:
        await client.connect()

        names = await client.get_tool_names()

        assert "list_files" in names
        assert "read_file" in names
        assert "search_code" in names
        assert "get_git_diff" in names

    finally:
        await client.close()


@pytest.mark.asyncio
async def test_real_mcp_tool_schema_contains_server_parameters(
    tmp_path,
):
    """
    Regression test for the original schema-drift problem.

    search_code.max_results exists on the MCP server,
    so it must automatically appear in the schema
    exposed to the LLM.
    """

    client = MCPRepositoryClient(
        repository_path=str(tmp_path)
    )

    try:
        await client.connect()

        definitions = (
            await client
            .get_openai_tool_definitions()
        )

        search_code = next(
            tool
            for tool in definitions
            if (
                tool["function"]["name"]
                == "search_code"
            )
        )

        properties = (
            search_code[
                "function"
            ][
                "parameters"
            ][
                "properties"
            ]
        )

        assert "keyword" in properties

        assert (
            "max_results"
            in properties
        )

    finally:
        await client.close()


@pytest.mark.asyncio
async def test_real_mcp_list_files(
    tmp_path,
):
    """
    Execute an actual MCP tool end-to-end.
    """

    (
        tmp_path
        / "hello.py"
    ).write_text(
        "print('hello')\n",
        encoding="utf-8",
    )

    client = MCPRepositoryClient(
        repository_path=str(tmp_path)
    )

    try:
        await client.connect()

        result = await client.call_tool(
            "list_files",
            {},
        )

        serialized = str(result)

        assert "hello.py" in serialized

    finally:
        await client.close()
