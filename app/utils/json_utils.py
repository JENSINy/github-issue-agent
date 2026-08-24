from __future__ import annotations

import json
from typing import Any


class JSONExtractionError(ValueError):
    """Raised when no valid JSON object can be found."""


def extract_json_object(
    content: str,
) -> dict[str, Any]:
    """
    Extract the first valid JSON object from an LLM response.

    The model may return explanatory text before or after
    the JSON object. This function searches for a valid
    JSON object instead of assuming the entire response
    contains JSON only.

    Example:

        Analysis completed.

        {
            "issue_summary": "...",
            "related_files": []
        }

    will return the parsed dictionary.
    """

    if not content.strip():
        raise JSONExtractionError(
            "LLM response is empty."
        )

    decoder = json.JSONDecoder()

    for index, character in enumerate(content):
        if character != "{":
            continue

        try:
            result, _ = decoder.raw_decode(
                content[index:]
            )

        except json.JSONDecodeError:
            continue

        if isinstance(result, dict):
            return result

    raise JSONExtractionError(
        "No valid JSON object was found "
        "in the LLM response."
    )
