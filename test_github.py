from app.services.github_service import (
    GitHubService,
)


def main() -> None:
    github = GitHubService()

    issue = github.get_issue(
        owner="psf",
        repo="requests",
        issue_number=1,
    )

    print("Number:")
    print(issue.number)

    print("\nTitle:")
    print(issue.title)

    print("\nAuthor:")
    print(issue.author)

    print("\nState:")
    print(issue.state)

    print("\nLabels:")
    print(issue.labels)

    print("\nBody:")
    print(issue.body)


if __name__ == "__main__":
    main()
