from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def build_task() -> SimpleNamespace:
    """Create a fake persisted task for API tests."""

    return SimpleNamespace(
        id=10,
        analysis_id=4,
        title="Fix order lookup error handling",
        description=(
            "Return a clear business error when "
            "the requested order does not exist."
        ),
        file_path="backend/orders.py",
        status="todo",
    )


def build_analysis() -> SimpleNamespace:
    """Create a fake persisted analysis for API tests."""

    return SimpleNamespace(
        id=4,
        github_owner="test-owner",
        github_repo="test-repo",
        issue_number=2,
        issue_title="Order lookup returns unclear error",
    )


def test_health_check() -> None:
    response = client.get(
        "/health"
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok"
    }


@patch(
    "app.api.routers.tasks.GitHubService"
)
@patch(
    "app.api.routers.tasks.create_analysis_service"
)
@patch(
    "app.api.routers.tasks.create_task_service"
)
def test_preview_github_issue_does_not_write_to_github(
    mock_create_task_service: Mock,
    mock_create_analysis_service: Mock,
    mock_github_service_class: Mock,
) -> None:
    """
    Preview must remain read-only.

    Generating a preview must never instantiate
    GitHubService or call create_issue().
    """

    task_service = Mock()
    task_service.get_task.return_value = (
        build_task()
    )

    analysis_service = Mock()
    analysis_service.get_analysis.return_value = (
        build_analysis()
    )

    mock_create_task_service.return_value = (
        task_service
    )
    mock_create_analysis_service.return_value = (
        analysis_service
    )

    response = client.get(
        "/api/tasks/10/github-issue/preview"
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["task_id"] == 10
    assert payload["github_owner"] == "test-owner"
    assert payload["github_repo"] == "test-repo"
    assert payload["title"] == (
        "Fix order lookup error handling"
    )

    assert (
        "backend/orders.py"
        in payload["body"]
    )

    assert (
        "Order lookup returns unclear error"
        in payload["body"]
    )

    mock_github_service_class.assert_not_called()


@patch(
    "app.api.routers.tasks.GitHubService"
)
@patch(
    "app.api.routers.tasks.create_analysis_service"
)
@patch(
    "app.api.routers.tasks.create_task_service"
)
def test_create_github_issue_calls_github_service(
    mock_create_task_service: Mock,
    mock_create_analysis_service: Mock,
    mock_github_service_class: Mock,
) -> None:
    """
    GitHub write occurs only through the explicit
    create endpoint.
    """

    task_service = Mock()
    task_service.get_task.return_value = (
        build_task()
    )

    analysis_service = Mock()
    analysis_service.get_analysis.return_value = (
        build_analysis()
    )

    mock_create_task_service.return_value = (
        task_service
    )
    mock_create_analysis_service.return_value = (
        analysis_service
    )

    github_service = Mock()

    github_service.create_issue.return_value = {
        "number": 25,
        "title": "Fix order lookup error handling",
        "html_url": (
            "https://github.com/"
            "test-owner/test-repo/issues/25"
        ),
        "state": "open",
    }

    mock_github_service_class.return_value = (
        github_service
    )

    response = client.post(
        "/api/tasks/10/github-issue",
        json={
            "title": (
                "Fix order lookup error handling"
            ),
            "body": (
                "Implement consistent order "
                "lookup error handling."
            ),
        },
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["number"] == 25
    assert payload["state"] == "open"

    github_service.create_issue.assert_called_once_with(
        owner="test-owner",
        repo="test-repo",
        title="Fix order lookup error handling",
        body=(
            "Implement consistent order "
            "lookup error handling."
        ),
    )


@patch(
    "app.api.routers.tasks.create_task_service"
)
def test_missing_task_returns_404(
    mock_create_task_service: Mock,
) -> None:
    task_service = Mock()
    task_service.get_task.return_value = None

    mock_create_task_service.return_value = (
        task_service
    )

    response = client.get(
        "/api/tasks/999/github-issue/preview"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Task not found."
    )


@patch(
    "app.api.routers.tasks.create_task_service"
)
def test_invalid_task_status_returns_400(
    mock_create_task_service: Mock,
) -> None:
    task_service = Mock()

    task_service.update_task_status.side_effect = (
        ValueError(
            "Invalid task status: deleted"
        )
    )

    mock_create_task_service.return_value = (
        task_service
    )

    response = client.patch(
        "/api/tasks/10",
        json={
            "status": "deleted"
        },
    )

    assert response.status_code == 400

    assert (
        "Invalid task status"
        in response.json()["detail"]
    )
