from app.agent.issue_agent import IssueAnalysisAgent
from app.agent.tool_executor import ToolExecutor
from app.services.deepseek_service import DeepSeekService
from app.services.repo_service import RepoService
from app.tools.repo_tools import RepoTools


def main() -> None:
    repo_path = "."

    repo_service = RepoService(repo_path)

    repo_tools = RepoTools(repo_service)

    tool_executor = ToolExecutor(repo_tools)

    llm_service = DeepSeekService()

    agent = IssueAnalysisAgent(
        llm_service=llm_service,
        tool_executor=tool_executor,
    )

    user_request = """
    请分析 RepoService 是否存在目录穿越风险。

    """

    result = agent.analyze(user_request)

    print("\n=== Agent Analysis ===\n")
    report = agent.analyze(user_request)

    print("\n=== Issue Summary ===\n")
    print(report.issue_summary)

    print("\n=== Related Files ===\n")

    for file in report.related_files:
        print(f"- {file.path}")
        print(f"  {file.reason}")

    print("\n=== Possible Causes ===\n")

    for cause in report.possible_causes:
        print(f"[{cause.confidence.upper()}]")
        print(cause.description)

        for evidence in cause.evidence:
            print(f"  - {evidence}")

    print("\n=== Modification Plan ===\n")

    for step in report.modification_plan:
        print(
            f"{step.order}. "
            f"{step.file}: "
            f"{step.action}"
        )

    print("\n=== Test Plan ===\n")

    for test in report.test_plan:
        print(
            f"- [{test.test_type}] "
            f"{test.name}"
        )

    print("\n=== Agent Trace ===\n")

    for trace in agent.traces:
        print(f"Step: {trace.step}")
        print(f"Tool: {trace.tool_name}")
        print(f"Arguments: {trace.arguments}")
        print(f"Result: {trace.result}")
        print("-" * 60)


if __name__ == "__main__":
    main()
