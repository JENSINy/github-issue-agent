from typing import Any


REPO_TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": (
                "List files inside the repository. "
                "Use this when you need to understand the project structure."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "Directory path relative to repository root. "
                            "Use '.' for the repository root."
                        ),
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Read the content of a text file inside the repository. "
                "Use this after locating a potentially relevant file."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "File path relative to repository root."
                        ),
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_code",
            "description": (
                "Search the repository for a keyword or code symbol. "
                "Returns matching file paths, line numbers, and code lines."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": (
                            "Keyword, function name, class name, "
                            "route name, or error text to search for."
                        ),
                    }
                },
                "required": ["keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_git_diff",
            "description": (
                "Read the current uncommitted Git diff. "
                "Use this when existing local changes may be related "
                "to the issue."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]

GITHUB_TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "read_issue",
            "description": (
                "Read a GitHub Issue from the repository "
                "currently being analyzed. "
                "Use this when the user refers to an "
                "Issue number."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "issue_number": {
                        "type": "integer",
                        "description": (
                            "GitHub Issue number."
                        ),
                    }
                },
                "required": [
                    "issue_number"
                ],
            },
        },
    },
]
AGENT_TOOL_DEFINITIONS = (
    REPO_TOOL_DEFINITIONS
    + GITHUB_TOOL_DEFINITIONS
)

