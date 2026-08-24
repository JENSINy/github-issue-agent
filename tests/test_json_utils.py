from __future__ import annotations

import pytest

from app.utils.json_utils import (
    JSONExtractionError,
    extract_json_object,
)


def test_extract_plain_json_object() -> None:
    content = """
    {
        "issue_summary": "Test issue",
        "related_files": []
    }
    """

    result = extract_json_object(content)

    assert result["issue_summary"] == "Test issue"
    assert result["related_files"] == []


def test_extract_json_with_explanatory_text() -> None:
    content = """
    I have collected enough evidence.

    {
        "issue_summary": "Order lookup fails",
        "related_files": [
            {
                "path": "backend/orders.py",
                "reason": "Contains order lookup logic"
            }
        ]
    }

    Analysis completed.
    """

    result = extract_json_object(content)

    assert result["issue_summary"] == "Order lookup fails"
    assert len(result["related_files"]) == 1


def test_extract_json_from_markdown_fence() -> None:
    content = """
    Here is the structured report:

    ```json
    {
        "issue_summary": "Example",
        "related_files": []
    }
    ```
    """

    result = extract_json_object(content)

    assert result["issue_summary"] == "Example"


def test_extract_json_ignores_invalid_brace_before_report() -> None:
    content = """
    This text contains an invalid object {not-json}.

    Final report:

    {
        "issue_summary": "Valid report",
        "related_files": []
    }
    """

    result = extract_json_object(content)

    assert result["issue_summary"] == "Valid report"


def test_empty_response_raises_error() -> None:
    with pytest.raises(
        JSONExtractionError,
        match="empty",
    ):
        extract_json_object("")


def test_response_without_json_raises_error() -> None:
    with pytest.raises(
        JSONExtractionError,
        match="No valid JSON object",
    ):
        extract_json_object(
            "The analysis completed successfully."
        )
