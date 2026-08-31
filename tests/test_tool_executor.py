from __future__ import annotations

from unittest.mock import AsyncMock, Mock

import pytest

from app.agent.tool_executor import (
    ToolExecutionError,
    ToolExecutor,
)
from app.mcp_client.repo_client import (
    MCPClientError,
)


@pytest.fixture
def repo_client():
    client = Mock()

    client.get_tool_names = AsyncMock(
        return_value={
            "list_files",
            "read_file",
            "search_code",
            "get_git_diff",
            "get_commit_history",
        }
    )

    client.call_tool = AsyncMock()

    return client


@pytest.fixture
def executor(repo_client):
    return ToolExecutor(
        repo_client=repo_client,
        github_tools=None,
    )


@pytest.mark.asyncio
async def test_initialize_discovers_mcp_tools(
    executor,
    repo_client,
):
    await executor.initialize()

    repo_client.get_tool_names.assert_awaited_once()

    assert (
        "get_commit_history"
        in executor._repo_tool_names
    )


@pytest.mark.asyncio
async def test_execute_dynamic_mcp_tool(
    executor,
    repo_client,
):
    """
    get_commit_history was never statically registered
    in ToolExecutor.

    If this test passes, MCP dynamic dispatch works.
    """

    repo_client.call_tool.return_value = [
        {
            "sha": "abc123",
            "message": "Initial commit",
        }
    ]

    await executor.initialize()

    result = await executor.execute(
        tool_name="get_commit_history",
        arguments={
            "limit": 10,
        },
    )

    assert result == [
        {
            "sha": "abc123",
            "message": "Initial commit",
        }
    ]

    repo_client.call_tool.assert_awaited_once_with(
        tool_name="get_commit_history",
        arguments={
            "limit": 10,
        },
    )


@pytest.mark.asyncio
async def test_execute_existing_mcp_tool(
    executor,
    repo_client,
):
    repo_client.call_tool.return_value = [
        "app/main.py",
        "app/models/analysis.py",
    ]

    await executor.initialize()

    result = await executor.execute(
        tool_name="list_files",
        arguments={},
    )

    assert result == [
        "app/main.py",
        "app/models/analysis.py",
    ]


@pytest.mark.asyncio
async def test_unknown_tool_is_rejected(
    executor,
):
    await executor.initialize()

    with pytest.raises(
        ToolExecutionError,
        match="Unknown tool",
    ):
        await executor.execute(
            tool_name="totally_fake_tool",
            arguments={},
        )


@pytest.mark.asyncio
async def test_mcp_error_becomes_tool_execution_error(
    executor,
    repo_client,
):
    repo_client.call_tool.side_effect = (
        MCPClientError(
            "repository exploded"
        )
    )

    await executor.initialize()

    with pytest.raises(
        ToolExecutionError,
        match="repository exploded",
    ):
        await executor.execute(
            tool_name="read_file",
            arguments={
                "path": "app/main.py",
            },
        )


@pytest.mark.asyncio
async def test_read_issue_uses_github_tool(
    repo_client,
):
    github_tools = Mock()

    github_tools.read_issue.return_value = {
        "number": 42,
        "title": "Example issue",
    }

    executor = ToolExecutor(
        repo_client=repo_client,
        github_tools=github_tools,
    )

    await executor.initialize()

    result = await executor.execute(
        tool_name="read_issue",
        arguments={
            "issue_number": 42,
        },
    )

    assert result == {
        "number": 42,
        "title": "Example issue",
    }

    github_tools.read_issue.assert_called_once_with(
        issue_number=42
    )


@pytest.mark.asyncio
async def test_read_issue_validates_arguments(
    repo_client,
):
    github_tools = Mock()

    executor = ToolExecutor(
        repo_client=repo_client,
        github_tools=github_tools,
    )

    await executor.initialize()

    with pytest.raises(
        ToolExecutionError,
        match="Invalid arguments",
    ):
        await executor.execute(
            tool_name="read_issue",
            arguments={
                "issue_number": 0,
            },
        )

    github_tools.read_issue.assert_not_called()


@pytest.mark.asyncio
async def test_read_issue_requires_github_configuration(
    executor,
):
    await executor.initialize()

    with pytest.raises(
        ToolExecutionError,
        match="not configured",
    ):
        await executor.execute(
            tool_name="read_issue",
            arguments={
                "issue_number": 42,
            },
        )
