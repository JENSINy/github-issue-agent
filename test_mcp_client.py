from __future__ import annotations

import asyncio

from app.mcp_client.repo_client import (
    MCPRepositoryClient,
)


REPOSITORY_PATH = (
    r"D:\project\agent\ecommerce-support-agent"
)


async def main() -> None:
    client = MCPRepositoryClient(
        repository_path=REPOSITORY_PATH
    )

    try:
        await client.connect()

        print(
            "\n=== list_files ===\n"
        )

        files = await client.list_files(
            "."
        )

        for path in files[:20]:
            print(path)

        print(
            "\n=== search_code ===\n"
        )

        results = await client.search_code(
            "order"
        )

        for result in results[:10]:
            print(result)

        python_file = next(
            (
                path
                for path in files
                if path.endswith(".py")
            ),
            None,
        )

        if python_file:
            print(
                "\n=== read_file ===\n"
            )

            content = await client.read_file(
                python_file
            )

            print(
                content[:2000]
            )

        print(
            "\n=== git_diff ===\n"
        )

        diff = await client.get_git_diff()

        print(diff)

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(
        main()
    )
