from __future__ import annotations

from app.agent.issue_agent import (
    IssueAnalysisAgent,
)
from app.agent.tool_definitions import (
    build_github_tool_definitions,
)
from app.agent.tool_executor import (
    ToolExecutor,
)
from app.database.database import (
    get_session,
)
from app.mcp_client.repo_client import (
    MCPRepositoryClient,
)
from app.repositories.analysis_repository import (
    AnalysisRepository,
)
from app.repositories.task_repository import (
    TaskRepository,
)
from app.services.analysis_service import (
    AnalysisService,
)
from app.services.deepseek_service import (
    DeepSeekService,
)
from app.services.github_service import (
    GitHubService,
)
from app.services.task_service import (
    TaskService,
)
from app.tools.github_tools import (
    GitHubTools,
)


def create_issue_analysis_agent(
    repo_path: str,
    github_owner: str | None = None,
    github_repo: str | None = None,
) -> IssueAnalysisAgent:
    """
    Build an Issue Analysis Agent.

    Repository tool definitions are obtained dynamically from MCP.
    Only application-local tools are configured here.
    """

    repo_client = MCPRepositoryClient(
        repository_path=repo_path
    )

    github_tools: GitHubTools | None = None

    local_tool_definitions = []

    if github_owner and github_repo:
        github_service = GitHubService()

        github_tools = GitHubTools(
            github_service=github_service,
            owner=github_owner,
            repo=github_repo,
        )

        local_tool_definitions.extend(
            build_github_tool_definitions()
        )

    tool_executor = ToolExecutor(
        repo_client=repo_client,
        github_tools=github_tools,
    )

    llm_service = DeepSeekService()

    return IssueAnalysisAgent(
        llm_service=llm_service,
        tool_executor=tool_executor,
        repo_client=repo_client,
        local_tool_definitions=(
            local_tool_definitions
        ),
    )


def create_analysis_service(
) -> AnalysisService:
    """Create AnalysisService."""

    session = get_session()

    repository = AnalysisRepository(
        session=session
    )

    return AnalysisService(
        repository=repository
    )


def create_task_service(
) -> TaskService:
    """Create TaskService."""

    session = get_session()

    repository = TaskRepository(
        session=session
    )

    return TaskService(
        repository=repository
    )
