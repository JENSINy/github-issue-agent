from __future__ import annotations


def parse_github_repository(
    value: str,
) -> tuple[str, str]:
    """
    Parse a GitHub repository reference.

    Supported formats:

    owner/repository

    https://github.com/owner/repository

    https://github.com/owner/repository.git
    """

    value = value.strip()

    github_prefix = "https://github.com/"

    if value.startswith(github_prefix):
        value = value[len(github_prefix):]

    value = value.strip("/")

    if value.endswith(".git"):
        value = value[:-4]

    parts = value.split("/")

    if len(parts) != 2:
        raise ValueError(
            "Invalid GitHub repository. "
            "Use owner/repository or a GitHub repository URL."
        )

    owner, repo = parts

    owner = owner.strip()
    repo = repo.strip()

    if not owner or not repo:
        raise ValueError(
            "Invalid GitHub repository."
        )

    return owner, repo
