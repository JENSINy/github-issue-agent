from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.mcp_client.repo_client import (
    MCPClientError,
    MCPRepositoryClient,
)


@pytest.fixture
def repo_client(tmp_path):
    """
    Create a repository client without actually starting MCP.

    __init__ checks that run_mcp_server.py exists in the project,
    which is true when the tests run from the real repository.
    """
    return MCPRepositoryClient(
        repository_path=str(tmp_path)
    )


@pytest.mark.asyncio
async def test_get_openai_tool_definitions_from_mcp(
    repo_client,
):
    """
    MCP tool metadata should be converted to
    OpenAI-compatible function tool definitions.

    No repository tool schema should need to be
    duplicated in tool_definitions.py.
    """

    repo_client.list_tools = AsyncMock(
        return_value=[
            SimpleNamespace(
                name="search_code",
                description="Search repository code.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string",
                        },
                        "max_results": {
                            "type": "integer",
                            "default": 50,
                        },
                    },
                    "required": [
                        "keyword",
                    ],
                },
            ),
            SimpleNamespace(
                name="read_file",
                description="Read a repository file.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                        },
                    },
                    "required": [
                        "path",
                    ],
                },
            ),
        ]
    )

    definitions = (
        await repo_client
        .get_openai_tool_definitions()
    )

    assert len(definitions) == 2

    search_tool = definitions[0]

    assert search_tool["type"] == "function"

    assert (
        search_tool["function"]["name"]
        == "search_code"
    )

    assert (
        search_tool["function"]["description"]
        == "Search repository code."
    )

    parameters = (
        search_tool["function"]["parameters"]
    )

    assert (
        parameters["properties"]["keyword"]
        ["type"]
        == "string"
    )

    assert (
        parameters["properties"]["max_results"]
        ["default"]
        == 50
    )


@pytest.mark.asyncio
async def test_get_tool_names_is_dynamic(
    repo_client,
):
    """
    Tool names must come directly from MCP.

    This test intentionally includes a tool that
    does not exist in the original Agent registry.
    """

    repo_client.list_tools = AsyncMock(
        return_value=[
            SimpleNamespace(
                name="list_files",
            ),
            SimpleNamespace(
                name="read_file",
            ),
            SimpleNamespace(
                name="get_commit_history",
            ),
        ]
    )

    names = await repo_client.get_tool_names()

    assert names == {
        "list_files",
        "read_file",
        "get_commit_history",
    }


@pytest.mark.asyncio
async def test_call_tool_returns_structured_content(
    repo_client,
):
    """
    Structured MCP results should be returned
    directly to the Agent.
    """

    result = SimpleNamespace(
        is_error=False,
        structured_content={
            "files": [
                "app/main.py",
                "app/config.py",
            ]
        },
        content=[],
    )

    repo_client._client = SimpleNamespace(
        call_tool=AsyncMock(
            return_value=result
        )
    )

    output = await repo_client.call_tool(
        "list_files",
        {
            "path": ".",
        },
    )

    assert output == {
        "files": [
            "app/main.py",
            "app/config.py",
        ]
    }

    repo_client._client.call_tool.assert_awaited_once_with(
        "list_files",
        {
            "path": ".",
        },
    )


@pytest.mark.asyncio
async def test_call_tool_unwraps_result_wrapper(
    repo_client,
):
    """
    MCP structured outputs such as

        {"result": [...]}

    should be unwrapped before being returned
    to the Agent.
    """

    result = SimpleNamespace(
        is_error=False,
        structured_content={
            "result": [
                "app/main.py",
                "app/services/github_service.py",
            ]
        },
        content=[],
    )

    repo_client._client = SimpleNamespace(
        call_tool=AsyncMock(
            return_value=result
        )
    )

    output = await repo_client.call_tool(
        "list_files",
        {},
    )

    assert output == [
        "app/main.py",
        "app/services/github_service.py",
    ]


@pytest.mark.asyncio
async def test_call_tool_decodes_json_text(
    repo_client,
):
    """
    Older/text MCP results should still work.
    """

    result = SimpleNamespace(
        is_error=False,
        structured_content=None,
        content=[
            SimpleNamespace(
                text=(
                    '{"path": "app/main.py", '
                    '"content": "hello"}'
                )
            )
        ],
    )

    repo_client._client = SimpleNamespace(
        call_tool=AsyncMock(
            return_value=result
        )
    )

    output = await repo_client.call_tool(
        "read_file",
        {
            "path": "app/main.py",
        },
    )

    assert output == {
        "path": "app/main.py",
        "content": "hello",
    }


@pytest.mark.asyncio
async def test_call_tool_raises_on_mcp_error(
    repo_client,
):
    """
    MCP tool errors must become MCPClientError.
    """

    result = SimpleNamespace(
        is_error=True,
        structured_content=None,
        content=[
            SimpleNamespace(
                text="File does not exist."
            )
        ],
    )

    repo_client._client = SimpleNamespace(
        call_tool=AsyncMock(
            return_value=result
        )
    )

    with pytest.raises(
        MCPClientError,
        match="File does not exist",
    ):
        await repo_client.call_tool(
            "read_file",
            {
                "path": "missing.py",
            },
        )


@pytest.mark.asyncio
async def test_call_tool_requires_connection(
    repo_client,
):
    """
    Calling MCP before connect() must fail clearly.
    """

    repo_client._client = None

    with pytest.raises(
        MCPClientError,
        match="not connected",
    ):
        await repo_client.call_tool(
            "list_files",
            {},
        )
