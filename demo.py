from app.services.repo_service import RepoService
from app.tools.repo_tools import RepoTools


def main() -> None:
    repo_service = RepoService(".")

    tools = RepoTools(repo_service)

    print("=== Files ===")

    for path in tools.list_files("."):
        print(path)

    print("\n=== Search ===")

    results = tools.search_code("RepoService")

    for result in results:
        print(
            f"{result['path']}:{result['line']} "
            f"{result['content']}"
        )

    print("\n=== Git Diff ===")

    print(tools.get_git_diff())


if __name__ == "__main__":
    main()
