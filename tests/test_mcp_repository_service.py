from __future__ import annotations

from pathlib import Path

import pytest

from app.mcp_server.repo_service import (
    MCPRepositoryError,
    MCPRepositoryService,
)


@pytest.fixture
def repository_path(
    tmp_path: Path,
) -> Path:
    """
    Build a small temporary repository.

    The tests never depend on the real project
    repository on the developer machine.
    """

    repo = tmp_path / "demo-repository"
    repo.mkdir()

    app_dir = repo / "app"
    app_dir.mkdir()

    main_file = app_dir / "main.py"
    main_file.write_text(
        (
            "def get_order(order_id: str):\n"
            "    return find_order(order_id)\n"
        ),
        encoding="utf-8",
    )

    service_file = app_dir / "order_service.py"
    service_file.write_text(
        (
            "def find_order(order_id: str):\n"
            "    return None\n"
        ),
        encoding="utf-8",
    )

    readme = repo / "README.md"
    readme.write_text(
        "# Demo Repository\n",
        encoding="utf-8",
    )

    ignored_dir = repo / ".venv"
    ignored_dir.mkdir()

    ignored_file = (
        ignored_dir
        / "should_not_be_visible.py"
    )
    ignored_file.write_text(
        "SECRET = 'hidden'\n",
        encoding="utf-8",
    )

    return repo


def test_list_files(
    repository_path: Path,
) -> None:
    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    files = service.list_files()

    assert "app/main.py" in files
    assert "app/order_service.py" in files
    assert "README.md" in files

    assert (
        ".venv/should_not_be_visible.py"
        not in files
    )


def test_read_file(
    repository_path: Path,
) -> None:
    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    content = service.read_file(
        "app/main.py"
    )

    assert "def get_order" in content
    assert "find_order" in content


def test_search_code(
    repository_path: Path,
) -> None:
    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    results = service.search_code(
        "find_order"
    )

    assert len(results) >= 2

    paths = {
        result["path"]
        for result in results
    }

    assert "app/main.py" in paths
    assert "app/order_service.py" in paths

    for result in results:
        assert "line_number" in result
        assert "content" in result


def test_search_code_is_case_insensitive(
    repository_path: Path,
) -> None:
    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    results = service.search_code(
        "FIND_ORDER"
    )

    assert len(results) >= 2


def test_empty_search_keyword_is_rejected(
    repository_path: Path,
) -> None:
    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    with pytest.raises(
        MCPRepositoryError,
        match="cannot be empty",
    ):
        service.search_code(
            "   "
        )


def test_parent_directory_traversal_is_rejected(
    repository_path: Path,
) -> None:
    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    with pytest.raises(
        MCPRepositoryError,
        match="outside the repository",
    ):
        service.read_file(
            "../outside.txt"
        )


def test_absolute_escape_is_rejected(
    repository_path: Path,
    tmp_path: Path,
) -> None:
    outside_file = (
        tmp_path
        / "outside.txt"
    )

    outside_file.write_text(
        "This file must not be readable.",
        encoding="utf-8",
    )

    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    with pytest.raises(
        MCPRepositoryError
    ):
        service.read_file(
            "../outside.txt"
        )


def test_ignored_directory_is_not_searched(
    repository_path: Path,
) -> None:
    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    results = service.search_code(
        "SECRET"
    )

    assert results == []


def test_large_file_is_truncated(
    repository_path: Path,
) -> None:
    large_file = (
        repository_path
        / "large.txt"
    )

    large_file.write_text(
        "A" * 200,
        encoding="utf-8",
    )

    service = MCPRepositoryService(
        repository_path=str(
            repository_path
        )
    )

    content = service.read_file(
        "large.txt",
        max_chars=50,
    )

    assert content.startswith(
        "A" * 50
    )

    assert (
        "[file truncated]"
        in content
    )
