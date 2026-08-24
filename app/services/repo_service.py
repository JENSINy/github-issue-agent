from __future__ import annotations

import subprocess
from pathlib import Path

from git import Repo
from git.exc import InvalidGitRepositoryError


class RepositoryAccessError(Exception):
    """Raised when repository access is invalid or unsafe."""


class RepoService:
    """Provides safe read-only access to a local source-code repository."""

    DEFAULT_IGNORED_DIRS = {
        ".git",
        ".idea",
        ".vscode",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        "dist",
        "build",
    }

    def __init__(self, repo_root: str | Path) -> None:
        self.repo_root = Path(repo_root).resolve()

        if not self.repo_root.exists():
            raise RepositoryAccessError(
                f"Repository does not exist: {self.repo_root}"
            )

        if not self.repo_root.is_dir():
            raise RepositoryAccessError(
                f"Repository path is not a directory: {self.repo_root}"
            )

    def _resolve_safe_path(self, relative_path: str | Path) -> Path:
        """
        Resolve a path while ensuring that it stays inside the repository.

        Prevents paths such as:
            ../../etc/passwd
        """

        requested_path = (self.repo_root / relative_path).resolve()

        try:
            requested_path.relative_to(self.repo_root)
        except ValueError as exc:
            raise RepositoryAccessError(
                f"Path escapes repository root: {relative_path}"
            ) from exc

        return requested_path

    def list_files(
        self,
        path: str = ".",
        max_depth: int = 4,
    ) -> list[str]:
        """
        Return repository files under the requested directory.

        Hidden/build/dependency directories are ignored.
        """

        root = self._resolve_safe_path(path)

        if not root.exists():
            raise RepositoryAccessError(
                f"Path does not exist: {path}"
            )

        if not root.is_dir():
            raise RepositoryAccessError(
                f"Path is not a directory: {path}"
            )

        files: list[str] = []

        for candidate in root.rglob("*"):
            relative_to_root = candidate.relative_to(root)

            if len(relative_to_root.parts) > max_depth:
                continue

            if any(
                part in self.DEFAULT_IGNORED_DIRS
                for part in relative_to_root.parts
            ):
                continue

            if candidate.is_file():
                repo_relative_path = candidate.relative_to(self.repo_root)
                files.append(repo_relative_path.as_posix())

        return sorted(files)

    def read_file(
        self,
        path: str,
        max_size_bytes: int = 100_000,
    ) -> str:
        """
        Read a UTF-8 text file from the repository.

        Large files are rejected to prevent excessive context usage.
        """

        file_path = self._resolve_safe_path(path)

        if not file_path.exists():
            raise RepositoryAccessError(
                f"File does not exist: {path}"
            )

        if not file_path.is_file():
            raise RepositoryAccessError(
                f"Path is not a file: {path}"
            )

        file_size = file_path.stat().st_size

        if file_size > max_size_bytes:
            raise RepositoryAccessError(
                f"File is too large: {file_size} bytes"
            )

        try:
            return file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise RepositoryAccessError(
                f"File is not valid UTF-8 text: {path}"
            ) from exc

    def search_code(
            self,
            keyword: str,
            max_results: int = 50,
    ) -> list[dict[str, object]]:
        """Search repository source code using ripgrep."""

        if not keyword.strip():
            raise ValueError("Search keyword cannot be empty.")

        command = [
            "rg",
            "--line-number",
            "--no-heading",
            "--color",
            "never",
            "--glob",
            "!.git/**",
            "--glob",
            "!.venv/**",
            "--glob",
            "!venv/**",
            "--glob",
            "!node_modules/**",
            "--glob",
            "!__pycache__/**",
            keyword,
            ".",
        ]

        try:
            result = subprocess.run(
                command,
                cwd=self.repo_root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except FileNotFoundError as exc:
            raise RepositoryAccessError(
                "ripgrep (rg) is not installed or not available in PATH."
            ) from exc

        # ripgrep:
        # 0 = matches found
        # 1 = no matches
        # >1 = actual error
        if result.returncode not in {0, 1}:
            raise RepositoryAccessError(
                "ripgrep search failed: "
                f"{(result.stderr or '').strip()}"
            )

        matches: list[dict[str, object]] = []

        for line in (result.stdout or "").splitlines():
            if len(matches) >= max_results:
                break

            parts = line.split(":", maxsplit=2)

            if len(parts) != 3:
                continue

            raw_path, raw_line_number, content = parts

            try:
                line_number = int(raw_line_number)
            except ValueError:
                continue

            matches.append(
                {
                    "path": Path(raw_path).as_posix(),
                    "line": line_number,
                    "content": content.strip(),
                }
            )

        return matches

    def get_git_diff(self) -> str:
        """
        Return current uncommitted Git diff.
        """

        try:
            repo = Repo(self.repo_root)
        except InvalidGitRepositoryError as exc:
            raise RepositoryAccessError(
                "Directory is not a Git repository."
            ) from exc

        return repo.git.diff()
