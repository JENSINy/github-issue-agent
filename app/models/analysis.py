from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RelatedFile(BaseModel):
    """A repository file related to the reported issue."""

    path: str = Field(
        description="Repository-relative file path."
    )

    reason: str = Field(
        description="Why this file is relevant to the issue."
    )


class PossibleCause(BaseModel):
    """A possible root cause identified during analysis."""

    description: str = Field(
        description="Description of the possible root cause."
    )

    confidence: Literal[
        "low",
        "medium",
        "high",
    ]

    evidence: list[str] = Field(
        default_factory=list
    )


class ModificationStep(BaseModel):
    """One recommended implementation step."""

    order: int

    file: str

    action: str

    details: str


class TestSuggestion(BaseModel):
    """A suggested test for validating the fix."""

    name: str

    description: str

    test_type: Literal[
        "unit",
        "integration",
        "regression",
        "concurrency",
        "other",
    ]


class AnalysisReport(BaseModel):
    """Structured result produced by the analysis Agent."""

    issue_summary: str

    related_files: list[RelatedFile] = Field(
        default_factory=list
    )

    possible_causes: list[PossibleCause] = Field(
        default_factory=list
    )

    modification_plan: list[ModificationStep] = Field(
        default_factory=list
    )

    test_plan: list[TestSuggestion] = Field(
        default_factory=list
    )

    risks: list[str] = Field(
        default_factory=list
    )
