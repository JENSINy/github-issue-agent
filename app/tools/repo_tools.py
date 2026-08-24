from app.services.repo_service import RepoService


class RepoTools:
    """
    Agent-facing repository tools.

    This layer exposes a small and stable API while RepoService
    handles filesystem and Git implementation details.
    """

    def __init__(self, repo_service: RepoService) -> None:
        self.repo_service = repo_service

    def list_files(
        self,
        path: str = ".",
    ) -> list[str]:
        return self.repo_service.list_files(path)

    def read_file(
        self,
        path: str,
    ) -> str:
        return self.repo_service.read_file(path)

    def search_code(
        self,
        keyword: str,
    ) -> list[dict[str, object]]:
        return self.repo_service.search_code(keyword)

    def get_git_diff(self) -> str:
        return self.repo_service.get_git_diff()
