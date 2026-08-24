from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class AgentTrace:
    """One tool execution performed by the Agent."""

    step: int

    tool_name: str

    arguments: dict[str, Any]

    result: Any
