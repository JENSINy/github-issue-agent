from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ReadIssueArguments(BaseModel):
    """
    Arguments accepted by the local read_issue Agent tool.
    """

    issue_number: int = Field(
        description="GitHub Issue number.",
        gt=0,
    )


def build_github_tool_definitions(
) -> list[dict[str, Any]]:
    """
    Build definitions for non-MCP Agent tools.

    Repository tools are intentionally not defined here. Their
    definitions come from MCP tools/list.
    """

    return [
        {
            "type": "function",
            "function": {
                "name": "read_issue",
                "description": (
                    "Read a GitHub Issue from the repository "
                    "currently being analyzed. "
                    "Use this when the user refers to an "
                    "Issue number."
                ),
                "parameters": (
                    ReadIssueArguments.model_json_schema()
                ),
            },
        }
    ]
