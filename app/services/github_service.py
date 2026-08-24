from __future__ import annotations

from typing import Any

import httpx

from app.core.config import settings
from app.models.github import GitHubIssue


class GitHubAPIError(Exception):
    """Raised when a GitHub API request fails."""


class GitHubService:
    """GitHub REST API service."""

    def __init__(
        self,
        token: str | None = None,
    ) -> None:
        self.base_url = (
            settings.github_api_base_url
        )

        self.token = (
            token
            if token is not None
            else settings.github_token
        )

    def _build_headers(
        self,
    ) -> dict[str, str]:
        """Build GitHub REST API headers."""

        headers = {
            "Accept": (
                "application/vnd.github+json"
            ),
        }

        if self.token:
            headers["Authorization"] = (
                f"Bearer {self.token}"
            )

        return headers

    def get_issue(
        self,
        owner: str,
        repo: str,
        issue_number: int,
    ) -> GitHubIssue:
        """Read one GitHub Issue."""

        if issue_number <= 0:
            raise ValueError(
                "Issue number must be greater than zero."
            )

        url = (
            f"{self.base_url}/repos/"
            f"{owner}/{repo}/issues/"
            f"{issue_number}"
        )

        try:
            response = httpx.get(
                url,
                headers=self._build_headers(),
                timeout=20.0,
            )

        except httpx.RequestError as exc:
            raise GitHubAPIError(
                f"Unable to connect to GitHub: {exc}"
            ) from exc

        self._raise_for_error(
            response
        )

        data = response.json()

        if "pull_request" in data:
            raise GitHubAPIError(
                f"#{issue_number} is a Pull Request, "
                "not a GitHub Issue."
            )

        return self._parse_issue(
            data
        )

    def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str,
    ) -> dict[str, Any]:
        """
        Create a GitHub Issue.

        This method performs a GitHub write operation.
        It should only be called after explicit user confirmation.
        """

        if not self.token:
            raise GitHubAPIError(
                "GITHUB_TOKEN is required "
                "to create GitHub Issues."
            )

        title = title.strip()
        body = body.strip()

        if not title:
            raise ValueError(
                "GitHub Issue title cannot be empty."
            )

        url = (
            f"{self.base_url}/repos/"
            f"{owner}/{repo}/issues"
        )

        try:
            response = httpx.post(
                url,
                headers=self._build_headers(),
                json={
                    "title": title,
                    "body": body,
                },
                timeout=20.0,
            )

        except httpx.RequestError as exc:
            raise GitHubAPIError(
                f"Unable to connect to GitHub: {exc}"
            ) from exc

        self._raise_for_error(
            response
        )

        data = response.json()

        return {
            "number": data["number"],
            "title": data["title"],
            "html_url": data["html_url"],
            "state": data["state"],
        }

    @staticmethod
    def _raise_for_error(
        response: httpx.Response,
    ) -> None:
        """Convert GitHub HTTP failures into readable errors."""

        if response.status_code in {
            200,
            201,
        }:
            return

        if response.status_code == 401:
            raise GitHubAPIError(
                "GitHub authentication failed. "
                "Check GITHUB_TOKEN."
            )

        if response.status_code == 403:
            raise GitHubAPIError(
                "GitHub request was forbidden. "
                "Check token permissions or rate limits."
            )

        if response.status_code == 404:
            raise GitHubAPIError(
                "GitHub repository or Issue was not found. "
                "Check repository name and token access."
            )

        if response.status_code == 422:
            raise GitHubAPIError(
                "GitHub rejected the request: "
                f"{response.text}"
            )

        raise GitHubAPIError(
            "GitHub API returned "
            f"{response.status_code}: "
            f"{response.text}"
        )

    @staticmethod
    def _parse_issue(
        data: dict[str, Any],
    ) -> GitHubIssue:
        """Convert GitHub JSON into GitHubIssue."""

        labels = [
            label["name"]
            for label in data.get(
                "labels",
                [],
            )
            if isinstance(
                label,
                dict,
            )
            and "name" in label
        ]

        user = (
            data.get("user")
            or {}
        )

        return GitHubIssue(
            number=data["number"],
            title=data["title"],
            body=data.get(
                "body"
            ) or "",
            state=data["state"],
            html_url=data[
                "html_url"
            ],
            author=user.get(
                "login",
                "unknown",
            ),
            labels=labels,
        )
