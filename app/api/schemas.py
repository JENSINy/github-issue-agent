from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.analysis import AnalysisReport


class AgentTraceResponse(BaseModel):
    """One Agent tool execution trace."""

    step: int

    tool_name: str

    arguments: dict[str, Any]

    result: Any


class RunAnalysisRequest(BaseModel):
    """Request body for running an Issue analysis."""

    repository_path: str = Field(
        min_length=1,
    )

    github_repository: str = Field(
        min_length=1,
    )

    issue_number: int = Field(
        ge=1,
    )


class RunAnalysisResponse(BaseModel):
    """Result returned after Agent analysis."""

    github_owner: str

    github_repo: str

    issue_number: int

    issue_title: str

    report: AnalysisReport

    traces: list[AgentTraceResponse] = Field(
        default_factory=list
    )


class SaveAnalysisRequest(BaseModel):
    """Request body for saving an analysis."""

    github_owner: str

    github_repo: str

    issue_number: int

    issue_title: str

    report: AnalysisReport


class SaveAnalysisResponse(BaseModel):
    """Response after saving an analysis."""

    analysis_id: int


class AnalysisListItemResponse(BaseModel):
    """Saved analysis summary."""

    id: int

    github_owner: str

    github_repo: str

    issue_number: int

    issue_title: str

    created_at: datetime


class AnalysisDetailResponse(BaseModel):
    """Full saved analysis."""

    id: int

    github_owner: str

    github_repo: str

    issue_number: int

    issue_title: str

    created_at: datetime

    report: AnalysisReport


class CreateTasksResponse(BaseModel):
    """Response after creating tasks."""

    created_count: int


class TaskResponse(BaseModel):
    """Development task returned by API."""

    id: int

    analysis_id: int

    title: str

    description: str

    file_path: str

    status: str


class UpdateTaskStatusRequest(BaseModel):
    """Request for updating task workflow state."""

    status: str


class GitHubIssuePreviewResponse(BaseModel):
    """Preview of the GitHub Issue before creation."""

    task_id: int

    github_owner: str

    github_repo: str

    title: str

    body: str


class CreateGitHubIssueRequest(BaseModel):
    """
    User-confirmed GitHub Issue content.

    The frontend sends the exact title/body
    that the user reviewed.
    """

    title: str = Field(
        min_length=1,
        max_length=256,
    )

    body: str = ""


class CreateGitHubIssueResponse(BaseModel):
    """GitHub Issue created after user confirmation."""

    number: int

    title: str

    html_url: str

    state: str
