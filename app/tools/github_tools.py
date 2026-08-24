from __future__ import annotations

from app.services.github_service import (
    GitHubService,
)


class GitHubTools:
    """Agent-facing GitHub tools."""

    def __init__(
        self,
        github_service: GitHubService,
        owner: str,
        repo: str,
    ) -> None:
        self.github_service = github_service

        self.owner = owner

        self.repo = repo

    def read_issue(
        self,
        issue_number: int,
    ) -> dict[str, object]:
        """Read one Issue from the configured GitHub repository."""

        issue = self.github_service.get_issue(
            owner=self.owner,
            repo=self.repo,
            issue_number=issue_number,
        )

        return {
            "number": issue.number,
            "title": issue.title,
            "body": issue.body,
            "state": issue.state,
            "author": issue.author,
            "labels": issue.labels,
            "url": issue.html_url,
        }
