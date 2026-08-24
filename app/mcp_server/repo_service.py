from __future__ import annotations

import subprocess
from pathlib import Path


class MCPRepositoryError(Exception):
    """Raised when MCP repository access fails."""


class MCPRepositoryService:
    """
    Read-only repository access used by the MCP server.

    This service intentionally provides no write operations.
    """

    IGNORED_DIRECTORIES = {
        ".git",
        ".idea",
        ".vscode",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".venv",
        "venv",
        "env",
        "node_modules",
        "dist",
        "build",
    }

    TEXT_EXTENSIONS = {
        ".py",
        ".txt",
        ".md",
        ".json",
        ".yaml",
        ".yml",
        ".toml",
        ".ini",
        ".cfg",
        ".html",
        ".css",
        ".js",
        ".ts",
        ".sql",
    }

    def __init__(
        self,
        repository_path: str,
    ) -> None:
        repository = Path(
            repository_path
        ).expanduser()

        try:
            repository = repository.resolve(
                strict=True
            )

        except FileNotFoundError as exc:
            raise MCPRepositoryError(
                f"Repository does not exist: "
                f"{repository_path}"
            ) from exc

        if not repository.is_dir():
            raise MCPRepositoryError(
                f"Repository path is not a directory: "
                f"{repository}"
            )

        self.repository_path = repository

    def _resolve_safe_path(
        self,
        relative_path: str,
    ) -> Path:
        """
        Resolve a path and prevent directory traversal.

        MCP clients must never be able to read files
        outside the configured repository.
        """

        relative_path = (
            relative_path
            .replace("\\", "/")
            .strip()
        )

        if relative_path in {
            "",
            ".",
            "/",
        }:
            return self.repository_path

        relative_path = (
            relative_path.lstrip("/")
        )

        candidate = (
            self.repository_path
            / relative_path
        ).resolve()

        try:
            candidate.relative_to(
                self.repository_path
            )

        except ValueError as exc:
            raise MCPRepositoryError(
                "Access outside the repository "
                "is not allowed."
            ) from exc

        return candidate

    def _should_ignore(
        self,
        path: Path,
    ) -> bool:
        """Return True for ignored directories."""

        return any(
            part in self.IGNORED_DIRECTORIES
            for part in path.parts
        )

    def list_files(
        self,
        path: str = ".",
        max_files: int = 500,
    ) -> list[str]:
        """
        Return files below a repository directory.
        """

        target = self._resolve_safe_path(
            path
        )

        if not target.exists():
            raise MCPRepositoryError(
                f"Path does not exist: {path}"
            )

        if not target.is_dir():
            raise MCPRepositoryError(
                f"Path is not a directory: {path}"
            )

        files: list[str] = []

        for item in target.rglob("*"):
            if len(files) >= max_files:
                break

            try:
                relative = item.relative_to(
                    self.repository_path
                )

            except ValueError:
                continue

            if self._should_ignore(
                relative
            ):
                continue

            if item.is_file():
                files.append(
                    relative.as_posix()
                )

        return sorted(files)

    def read_file(
        self,
        path: str,
        max_chars: int = 30_000,
    ) -> str:
        """
        Read one text file from the repository.
        """

        target = self._resolve_safe_path(
            path
        )

        if not target.exists():
            raise MCPRepositoryError(
                f"File does not exist: {path}"
            )

        if not target.is_file():
            raise MCPRepositoryError(
                f"Path is not a file: {path}"
            )

        try:
            content = target.read_text(
                encoding="utf-8"
            )

        except UnicodeDecodeError:
            try:
                content = target.read_text(
                    encoding="utf-8",
                    errors="replace",
                )

            except OSError as exc:
                raise MCPRepositoryError(
                    f"Unable to read file: {path}"
                ) from exc

        except OSError as exc:
            raise MCPRepositoryError(
                f"Unable to read file: {path}"
            ) from exc

        if len(content) > max_chars:
            content = (
                content[:max_chars]
                + "\n\n"
                + "... [file truncated]"
            )

        return content

    def search_code(
        self,
        keyword: str,
        max_results: int = 100,
    ) -> list[dict[str, object]]:
        """
        Search text files for a keyword.

        The search is case-insensitive and returns
        file path, line number, and matching line.
        """

        keyword = keyword.strip()

        if not keyword:
            raise MCPRepositoryError(
                "Search keyword cannot be empty."
            )

        keyword_lower = keyword.lower()

        results: list[dict[str, object]] = []

        for file_path in self.repository_path.rglob(
            "*"
        ):
            if len(results) >= max_results:
                break

            if not file_path.is_file():
                continue

            try:
                relative = file_path.relative_to(
                    self.repository_path
                )

            except ValueError:
                continue

            if self._should_ignore(
                relative
            ):
                continue

            if (
                file_path.suffix.lower()
                not in self.TEXT_EXTENSIONS
            ):
                continue

            try:
                content = file_path.read_text(
                    encoding="utf-8",
                    errors="replace",
                )

            except OSError:
                continue

            for line_number, line in enumerate(
                content.splitlines(),
                start=1,
            ):
                if (
                    keyword_lower
                    not in line.lower()
                ):
                    continue

                results.append(
                    {
                        "path": (
                            relative.as_posix()
                        ),
                        "line_number": (
                            line_number
                        ),
                        "content": (
                            line.strip()
                        ),
                    }
                )

                if (
                    len(results)
                    >= max_results
                ):
                    break

        return results

    def get_git_diff(
        self,
    ) -> str:
        """
        Return the current repository Git diff.

        This command is read-only.
        """

        try:
            result = subprocess.run(
                [
                    "git",
                    "diff",
                    "--",
                ],
                cwd=self.repository_path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
            )

        except FileNotFoundError as exc:
            raise MCPRepositoryError(
                "Git is not installed or "
                "is not available on PATH."
            ) from exc

        except subprocess.TimeoutExpired as exc:
            raise MCPRepositoryError(
                "git diff timed out."
            ) from exc

        if result.returncode != 0:
            error_message = (
                result.stderr.strip()
                or "Unknown Git error."
            )

            raise MCPRepositoryError(
                f"Unable to read Git diff: "
                f"{error_message}"
            )

        diff = result.stdout

        if not diff.strip():
            return "Working tree has no unstaged diff."

        if len(diff) > 30_000:
            return (
                diff[:30_000]
                + "\n\n"
                + "... [diff truncated]"
            )

        return diff

    def get_repository_info(
        self,
    ) -> dict[str, object]:
        """
        Return basic information about the repository.
        """

        files = self.list_files(
            max_files=500
        )

        python_files = [
            path
            for path in files
            if path.endswith(".py")
        ]

        return {
            "repository_path": str(
                self.repository_path
            ),
            "file_count": len(files),
            "python_file_count": len(
                python_files
            ),
        }
