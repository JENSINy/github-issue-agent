from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.agent.tool_definitions import (
    ReadIssueArguments,
    build_github_tool_definitions,
)


def test_read_issue_schema_generated_by_pydantic():
    schema = (
        ReadIssueArguments.model_json_schema()
    )

    assert schema["type"] == "object"

    assert "issue_number" in (
        schema["properties"]
    )

    issue_number_schema = (
        schema["properties"]["issue_number"]
    )

    assert (
        issue_number_schema["type"]
        == "integer"
    )

    assert (
        "issue_number"
        in schema["required"]
    )


def test_build_github_tool_definitions():
    definitions = (
        build_github_tool_definitions()
    )

    assert len(definitions) == 1

    function = (
        definitions[0]["function"]
    )

    assert (
        function["name"]
        == "read_issue"
    )

    assert (
        function["parameters"]
        == ReadIssueArguments.model_json_schema()
    )


def test_read_issue_arguments_reject_invalid_number():
    with pytest.raises(ValidationError):
        ReadIssueArguments(
            issue_number=0
        )
