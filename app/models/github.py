from __future__ import annotations

from pydantic import BaseModel, Field


class GitHubUser(BaseModel):
    """Minimal GitHub user information."""

    login: str


class GitHubIssue(BaseModel):
    """Issue information required by the Agent."""

    number: int

    title: str

    body: str = ""

    state: str

    html_url: str

    author: str

    labels: list[str] = Field(
        default_factory=list
    )

    def to_analysis_prompt(self) -> str:
        """
        Convert the Issue into a user request
        suitable for the analysis Agent.
        """

        labels_text = (
            ", ".join(self.labels)
            if self.labels
            else "None"
        )

        return f"""
Analyze the following GitHub Issue.

Issue Number:
#{self.number}

Title:
{self.title}

Description:
{self.body or "No description provided."}

State:
{self.state}

Labels:
{labels_text}

Please inspect the repository and identify:

1. Relevant files.
2. Possible root causes.
3. Repository evidence.
4. Recommended code changes.
5. Required tests.
6. Risks and uncertainties.
""".strip()
