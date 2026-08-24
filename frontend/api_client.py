from __future__ import annotations

from typing import Any

import httpx


class APIClientError(Exception):
    """Raised when a backend API request fails."""


class APIClient:
    """HTTP client used by Streamlit."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
    ) -> None:
        self.base_url = base_url.rstrip("/")

    def _handle_response(
        self,
        response: httpx.Response,
    ) -> Any:
        """Validate and decode an API response."""

        if response.is_success:
            return response.json()

        try:
            payload = response.json()

            detail = payload.get(
                "detail",
                response.text,
            )

        except ValueError:
            detail = response.text

        raise APIClientError(
            f"API request failed "
            f"({response.status_code}): "
            f"{detail}"
        )

    def run_analysis(
        self,
        repository_path: str,
        github_repository: str,
        issue_number: int,
    ) -> dict[str, Any]:
        """Run GitHub Issue analysis."""

        try:
            response = httpx.post(
                f"{self.base_url}/api/analyses/run",
                json={
                    "repository_path": repository_path,
                    "github_repository": github_repository,
                    "issue_number": issue_number,
                },
                timeout=180.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def save_analysis(
        self,
        analysis_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Persist one analysis."""

        try:
            response = httpx.post(
                f"{self.base_url}/api/analyses",
                json=analysis_data,
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def list_analyses(
        self,
    ) -> list[dict[str, Any]]:
        """Return analysis history."""

        try:
            response = httpx.get(
                f"{self.base_url}/api/analyses",
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def get_analysis(
        self,
        analysis_id: int,
    ) -> dict[str, Any]:
        """Return one saved analysis."""

        try:
            response = httpx.get(
                (
                    f"{self.base_url}"
                    f"/api/analyses/{analysis_id}"
                ),
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def create_tasks(
        self,
        analysis_id: int,
        analysis_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Create tasks from an analysis."""

        try:
            response = httpx.post(
                (
                    f"{self.base_url}"
                    f"/api/analyses/"
                    f"{analysis_id}/tasks"
                ),
                json=analysis_data,
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def list_tasks(
        self,
        analysis_id: int | None = None,
    ) -> list[dict[str, Any]]:
        """Return development tasks."""

        params = {}

        if analysis_id is not None:
            params["analysis_id"] = (
                analysis_id
            )

        try:
            response = httpx.get(
                f"{self.base_url}/api/tasks",
                params=params,
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def update_task_status(
        self,
        task_id: int,
        status: str,
    ) -> dict[str, Any]:
        """Update task status."""

        try:
            response = httpx.patch(
                (
                    f"{self.base_url}"
                    f"/api/tasks/{task_id}"
                ),
                json={
                    "status": status
                },
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def delete_task(
        self,
        task_id: int,
    ) -> dict[str, Any]:
        """Delete one development task."""

        try:
            response = httpx.delete(
                (
                    f"{self.base_url}"
                    f"/api/tasks/{task_id}"
                ),
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def delete_tasks_by_analysis(
        self,
        analysis_id: int,
    ) -> dict[str, Any]:
        """Delete all tasks from one analysis."""

        try:
            response = httpx.delete(
                (
                    f"{self.base_url}"
                    "/api/tasks/by-analysis/"
                    f"{analysis_id}"
                ),
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def preview_github_issue(
        self,
        task_id: int,
    ) -> dict[str, Any]:
        """Generate a GitHub Issue preview."""

        try:
            response = httpx.get(
                (
                    f"{self.base_url}"
                    f"/api/tasks/{task_id}"
                    "/github-issue/preview"
                ),
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )

    def create_github_issue(
        self,
        task_id: int,
        title: str,
        body: str,
    ) -> dict[str, Any]:
        """Create a GitHub Issue."""

        try:
            response = httpx.post(
                (
                    f"{self.base_url}"
                    f"/api/tasks/{task_id}"
                    "/github-issue"
                ),
                json={
                    "title": title,
                    "body": body,
                },
                timeout=30.0,
            )

        except httpx.RequestError as exc:
            raise APIClientError(
                "Unable to connect to "
                "the FastAPI backend."
            ) from exc

        return self._handle_response(
            response
        )
