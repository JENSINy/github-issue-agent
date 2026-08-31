from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import (
    AsyncMock,
    Mock,
)

import pytest

from app.agent.issue_agent import (
    AgentExecutionError,
    IssueAnalysisAgent,
)
from app.models.analysis import (
    AnalysisReport,
)


@pytest.fixture
def repo_client():
    client = Mock()

    client.connect = AsyncMock()
    client.close = AsyncMock()

    client.get_openai_tool_definitions = (
        AsyncMock(
            return_value=[
                {
                    "type": "function",
                    "function": {
                        "name": "search_code",
                        "description": (
                            "Search repository code."
                        ),
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "keyword": {
                                    "type": "string"
                                }
                            },
                            "required": [
                                "keyword"
                            ],
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": (
                            "get_commit_history"
                        ),
                        "description": (
                            "Read Git commit history."
                        ),
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "limit": {
                                    "type": "integer"
                                }
                            },
                        },
                    },
                },
            ]
        )
    )

    return client


@pytest.fixture
def tool_executor():
    executor = Mock()

    executor.initialize = AsyncMock()

    executor.execute = AsyncMock(
        return_value={
            "matches": [
                "app/main.py"
            ]
        }
    )

    return executor


@pytest.fixture
def llm_service():
    return Mock()


@pytest.fixture
def agent(
    repo_client,
    tool_executor,
    llm_service,
):
    return IssueAnalysisAgent(
        llm_service=llm_service,
        tool_executor=tool_executor,
        repo_client=repo_client,
        local_tool_definitions=[
            {
                "type": "function",
                "function": {
                    "name": "read_issue",
                    "description": (
                        "Read GitHub Issue."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "issue_number": {
                                "type": "integer"
                            }
                        },
                        "required": [
                            "issue_number"
                        ],
                    },
                },
            }
        ],
    )


def valid_report_json() -> str:
    """
    Produce JSON matching the repository's
    AnalysisReport model.
    """

    return json.dumps(
        {
            "issue_summary": (
                "Search fails when configuration "
                "is missing."
            ),
            "related_files": [
                {
                    "path": (
                        "app/services/"
                        "github_service.py"
                    ),
                    "reason": (
                        "Contains the failing "
                        "request logic."
                    ),
                }
            ],
            "possible_causes": [
                {
                    "description": (
                        "Missing validation."
                    ),
                    "confidence": "high",
                    "evidence": [
                        "Input is used directly."
                    ],
                }
            ],
            "modification_plan": [
                {
                    "order": 1,
                    "file": (
                        "app/services/"
                        "github_service.py"
                    ),
                    "action": (
                        "Validate input"
                    ),
                    "details": (
                        "Validate configuration "
                        "before the request."
                    ),
                }
            ],
            "test_plan": [
                {
                    "name": (
                        "test_missing_config"
                    ),
                    "description": (
                        "Verify missing config "
                        "is rejected."
                    ),
                    "test_type": "unit",
                }
            ],
            "risks": [
                "Existing callers may depend "
                "on old behavior."
            ],
        }
    )


@pytest.mark.asyncio
async def test_build_tool_definitions_combines_mcp_and_local(
    agent,
    repo_client,
):
    definitions = (
        await agent._build_tool_definitions()
    )

    names = {
        item["function"]["name"]
        for item in definitions
    }

    assert names == {
        "search_code",
        "get_commit_history",
        "read_issue",
    }

    (
        repo_client
        .get_openai_tool_definitions
        .assert_awaited_once()
    )


@pytest.mark.asyncio
async def test_dynamic_new_mcp_tool_reaches_agent(
    agent,
):
    """
    This is the schema-drift regression test.

    get_commit_history exists only in MCP metadata.
    Nothing in IssueAnalysisAgent knows about it
    explicitly.
    """

    definitions = (
        await agent._build_tool_definitions()
    )

    names = [
        definition["function"]["name"]
        for definition in definitions
    ]

    assert (
        "get_commit_history"
        in names
    )


def test_parse_valid_report(
    agent,
):
    report = agent._parse_report(
        valid_report_json()
    )

    assert isinstance(
        report,
        AnalysisReport,
    )

    assert (
        report.issue_summary
        == (
            "Search fails when configuration "
            "is missing."
        )
    )

    assert (
        report.possible_causes[0].confidence
        == "high"
    )

    assert (
        report.test_plan[0].test_type
        == "unit"
    )


def test_parse_report_rejects_empty_response(
    agent,
):
    with pytest.raises(
        AgentExecutionError,
        match="empty",
    ):
        agent._parse_report(None)


def test_parse_report_rejects_invalid_json(
    agent,
):
    with pytest.raises(
        AgentExecutionError,
        match="did not match AnalysisReport",
    ):
        agent._parse_report(
            "this is not json"
        )


def test_parse_report_rejects_wrong_schema(
    agent,
):
    content = json.dumps(
        {
            "something_else": True
        }
    )

    with pytest.raises(
        AgentExecutionError,
        match="did not match AnalysisReport",
    ):
        agent._parse_report(content)


@pytest.mark.asyncio
async def test_execute_tool_call_records_trace(
    agent,
    tool_executor,
):
    tool_call = SimpleNamespace(
        id="call_123",
        function=SimpleNamespace(
            name="search_code",
            arguments=json.dumps(
                {
                    "keyword": (
                        "GitHubService"
                    )
                }
            ),
        ),
    )

    messages = []

    await agent._execute_tool_call(
        step=1,
        tool_call=tool_call,
        messages=messages,
    )

    (
        tool_executor.execute
        .assert_awaited_once_with(
            tool_name="search_code",
            arguments={
                "keyword": (
                    "GitHubService"
                )
            },
        )
    )

    assert len(agent.traces) == 1

    trace = agent.traces[0]

    assert trace.step == 1
    assert trace.tool_name == "search_code"

    assert trace.arguments == {
        "keyword": "GitHubService"
    }

    assert trace.result == {
        "matches": [
            "app/main.py"
        ]
    }

    assert len(messages) == 1

    assert (
        messages[0]["role"]
        == "tool"
    )

    assert (
        messages[0]["tool_call_id"]
        == "call_123"
    )


@pytest.mark.asyncio
async def test_execute_tool_call_rejects_invalid_json(
    agent,
    tool_executor,
):
    tool_call = SimpleNamespace(
        id="call_bad",
        function=SimpleNamespace(
            name="search_code",
            arguments="{broken json",
        ),
    )

    with pytest.raises(
        AgentExecutionError,
        match="Invalid arguments",
    ):
        await agent._execute_tool_call(
            step=1,
            tool_call=tool_call,
            messages=[],
        )

    tool_executor.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_execute_tool_call_requires_object_arguments(
    agent,
    tool_executor,
):
    """
    A model returning JSON like [] must not be passed
    to ToolExecutor.
    """

    tool_call = SimpleNamespace(
        id="call_bad_type",
        function=SimpleNamespace(
            name="search_code",
            arguments='["not", "an", "object"]',
        ),
    )

    with pytest.raises(
        AgentExecutionError,
        match="must be a JSON object",
    ):
        await agent._execute_tool_call(
            step=1,
            tool_call=tool_call,
            messages=[],
        )

    tool_executor.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_analyze_connects_initializes_and_closes_mcp(
    agent,
    repo_client,
    tool_executor,
    llm_service,
):
    """
    Test a complete Agent execution where the model
    immediately finishes reasoning and then produces
    the structured report.
    """

    reasoning_message = SimpleNamespace(
        tool_calls=None,
        content=(
            "Repository analysis complete."
        ),
        model_dump=Mock(
            return_value={
                "role": "assistant",
                "content": (
                    "Repository analysis complete."
                ),
            }
        ),
    )

    report_message = SimpleNamespace(
        content=valid_report_json()
    )

    llm_service.chat.side_effect = [
        reasoning_message,
        report_message,
    ]

    report = await agent.analyze(
        "Analyze issue #42"
    )

    assert isinstance(
        report,
        AnalysisReport,
    )

    repo_client.connect.assert_awaited_once()

    (
        tool_executor.initialize
        .assert_awaited_once()
    )

    repo_client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_analyze_closes_mcp_on_failure(
    agent,
    repo_client,
    llm_service,
):
    """
    MCP must also be closed when model execution fails.
    """

    llm_service.chat.side_effect = (
        RuntimeError(
            "model unavailable"
        )
    )

    with pytest.raises(
        RuntimeError,
        match="model unavailable",
    ):
        await agent.analyze(
            "Analyze issue #42"
        )

    repo_client.close.assert_awaited_once()
