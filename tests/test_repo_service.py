from pathlib import Path

import pytest

from app.services.repo_service import (
    RepositoryAccessError,
    RepoService,
)


def test_read_file(tmp_path: Path) -> None:
    test_file = tmp_path / "hello.py"
    test_file.write_text(
        "print('hello')",
        encoding="utf-8",
    )

    service = RepoService(tmp_path)

    content = service.read_file("hello.py")

    assert content == "print('hello')"


def test_list_files(tmp_path: Path) -> None:
    source_dir = tmp_path / "app"
    source_dir.mkdir()

    test_file = source_dir / "main.py"
    test_file.write_text(
        "print('hello')",
        encoding="utf-8",
    )

    service = RepoService(tmp_path)

    files = service.list_files()

    assert "app/main.py" in files


def test_path_traversal_is_blocked(
    tmp_path: Path,
) -> None:
    service = RepoService(tmp_path)

    with pytest.raises(RepositoryAccessError):
        service.read_file("../../etc/passwd")


def test_missing_file_raises_error(
    tmp_path: Path,
) -> None:
    service = RepoService(tmp_path)

    with pytest.raises(RepositoryAccessError):
        service.read_file("missing.py")
