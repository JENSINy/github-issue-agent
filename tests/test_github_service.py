from __future__ import annotations

from unittest.mock import Mock, patch

import pytest

from app.services.github_service import (
    GitHubAPIError,
    GitHubService,
)


@patch(
    "app.services.github_service.httpx.get"
)
def test_get_issue(
    mock_get: Mock,
) -> None:
    response = Mock()

    response.status_code = 200
    response.json.return_value = {
        "number": 2,
        "title": "Order lookup error",
        "body": "Order lookup should return a clear error.",
        "state": "open",
        "html_url": (
            "https://github.com/test/repo/issues/2"
        ),
        "user": {
            "login": "alice"
        },
        "labels": [],
    }

    mock_get.return_value = response

    service = GitHubService(
        token="fake-token"
    )

    issue = service.get_issue(
        owner="test",
        repo="repo",
        issue_number=2,
    )

    assert issue.number == 2
    assert issue.title == "Order lookup error"

    mock_get.assert_called_once()


@patch(
    "app.services.github_service.httpx.get"
)
def test_pull_request_is_rejected(
    mock_get: Mock,
) -> None:
    response = Mock()

    response.status_code = 200
    response.json.return_value = {
        "number": 1,
        "title": "Refactor readability",
        "body": "",
        "state": "closed",
        "html_url": (
            "https://github.com/test/repo/pull/1"
        ),
        "user": {
            "login": "alice"
        },
        "labels": [],
        "pull_request": {
            "url": (
                "https://api.github.com/"
                "repos/test/repo/pulls/1"
            )
        },
    }

    mock_get.return_value = response

    service = GitHubService(
        token="fake-token"
    )

    with pytest.raises(
        GitHubAPIError,
        match="Pull Request",
    ):
        service.get_issue(
            owner="test",
            repo="repo",
            issue_number=1,
        )


@patch(
    "app.services.github_service.httpx.post"
)
def test_create_issue(
    mock_post: Mock,
) -> None:
    response = Mock()

    response.status_code = 201
    response.json.return_value = {
        "number": 10,
        "title": "Fix order lookup",
        "html_url": (
            "https://github.com/test/repo/issues/10"
        ),
        "state": "open",
    }

    mock_post.return_value = response

    service = GitHubService(
        token="fake-token"
    )

    result = service.create_issue(
        owner="test",
        repo="repo",
        title="Fix order lookup",
        body="Implement proper error handling.",
    )

    assert result["number"] == 10
    assert result["title"] == "Fix order lookup"
    assert result["state"] == "open"

    mock_post.assert_called_once()

    _, kwargs = mock_post.call_args

    assert kwargs["json"] == {
        "title": "Fix order lookup",
        "body": "Implement proper error handling.",
    }


def test_create_issue_requires_token() -> None:
    service = GitHubService(
        token=""
    )

    with pytest.raises(
        GitHubAPIError,
        match="GITHUB_TOKEN",
    ):
        service.create_issue(
            owner="test",
            repo="repo",
            title="Test Issue",
            body="Test body",
        )


def test_create_issue_rejects_empty_title() -> None:
    service = GitHubService(
        token="fake-token"
    )

    with pytest.raises(
        ValueError,
        match="title cannot be empty",
    ):
        service.create_issue(
            owner="test",
            repo="repo",
            title="   ",
            body="Test body",
        )
