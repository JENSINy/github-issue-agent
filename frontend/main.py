from __future__ import annotations

from typing import Any

import streamlit as st

from app.models.analysis import AnalysisReport
from frontend.api_client import (
    APIClient,
    APIClientError,
)
import os


# ---------------------------------------------------------------------------
# Streamlit configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="GitHub Issue Analysis Agent",
    page_icon="🔎",
    layout="wide",
)


# ---------------------------------------------------------------------------
# API client
# ---------------------------------------------------------------------------

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000",
)

api_client = APIClient(
    base_url=BACKEND_URL
)



# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

def initialize_session_state() -> None:
    """Initialize values that survive Streamlit reruns."""

    if "analysis_report" not in st.session_state:
        st.session_state.analysis_report = None

    if "analysis_context" not in st.session_state:
        st.session_state.analysis_context = None

    if "agent_traces" not in st.session_state:
        st.session_state.agent_traces = []

    if "saved_analysis_id" not in st.session_state:
        st.session_state.saved_analysis_id = None

    if "tasks_created" not in st.session_state:
        st.session_state.tasks_created = False

    if "history_report" not in st.session_state:
        st.session_state.history_report = None

    if "history_context" not in st.session_state:
        st.session_state.history_context = None
    if "github_issue_preview" not in st.session_state:
        st.session_state.github_issue_preview = None


# ---------------------------------------------------------------------------
# Analysis report rendering
# ---------------------------------------------------------------------------

def render_related_files(
    report: AnalysisReport,
) -> None:
    """Render files related to the Issue."""

    st.subheader("Related Files")

    if not report.related_files:
        st.info(
            "No related files were identified."
        )
        return

    for related_file in report.related_files:
        with st.expander(
            related_file.path
        ):
            st.write(
                related_file.reason
            )


def render_possible_causes(
    report: AnalysisReport,
) -> None:
    """Render possible root causes."""

    st.subheader("Possible Causes")

    if not report.possible_causes:
        st.info(
            "No possible causes were identified."
        )
        return

    for index, cause in enumerate(
        report.possible_causes,
        start=1,
    ):
        st.markdown(
            f"### Cause {index}"
        )

        st.markdown(
            f"Confidence: `{cause.confidence}`"
        )

        st.write(
            cause.description
        )

        if cause.evidence:
            st.markdown(
                "**Evidence**"
            )

            for evidence in cause.evidence:
                st.markdown(
                    f"- {evidence}"
                )


def render_modification_plan(
    report: AnalysisReport,
) -> None:
    """Render recommended implementation steps."""

    st.subheader("Modification Plan")

    if not report.modification_plan:
        st.info(
            "No modification plan was generated."
        )
        return

    for step in report.modification_plan:
        st.markdown(
            f"### {step.order}. {step.action}"
        )

        st.markdown(
            f"File: `{step.file}`"
        )

        st.write(
            step.details
        )


def render_test_plan(
    report: AnalysisReport,
) -> None:
    """Render suggested tests."""

    st.subheader("Test Plan")

    if not report.test_plan:
        st.info(
            "No test suggestions were generated."
        )
        return

    for test in report.test_plan:
        st.markdown(
            f"### {test.name}"
        )

        st.markdown(
            f"Type: `{test.test_type}`"
        )

        st.write(
            test.description
        )


def render_risks(
    report: AnalysisReport,
) -> None:
    """Render risks and uncertainties."""

    st.subheader(
        "Risks & Uncertainties"
    )

    if not report.risks:
        st.info(
            "No major risks were identified."
        )
        return

    for risk in report.risks:
        st.markdown(
            f"- {risk}"
        )


def render_report(
    report: AnalysisReport,
) -> None:
    """Render a complete structured analysis report."""

    st.header(
        "Analysis Result"
    )

    st.subheader(
        "Issue Summary"
    )

    st.write(
        report.issue_summary
    )

    st.divider()

    render_related_files(
        report
    )

    st.divider()

    render_possible_causes(
        report
    )

    st.divider()

    render_modification_plan(
        report
    )

    st.divider()

    render_test_plan(
        report
    )

    st.divider()

    render_risks(
        report
    )


# ---------------------------------------------------------------------------
# Agent Trace
# ---------------------------------------------------------------------------

def truncate_text(
    text: str,
    max_chars: int = 3000,
) -> str:
    """Limit long trace results displayed in the UI."""

    if len(text) <= max_chars:
        return text

    return (
        text[:max_chars]
        + "\n\n... [truncated]"
    )


def render_trace_result(
    result: Any,
) -> None:
    """Render one Agent tool result."""

    if isinstance(
        result,
        (dict, list),
    ):
        st.json(
            result
        )
        return

    st.code(
        truncate_text(
            str(result)
        ),
        language=None,
    )


def render_agent_trace(
    traces: list[dict[str, Any]],
) -> None:
    """Render Agent tool execution history."""

    with st.expander(
        "Agent Execution Trace",
        expanded=False,
    ):
        if not traces:
            st.info(
                "No Agent tool calls were recorded."
            )
            return

        for index, trace in enumerate(
            traces,
            start=1,
        ):
            st.markdown(
                f"### Tool Call {index}"
            )

            st.markdown(
                f"Step: `{trace.get('step')}`"
            )

            st.markdown(
                f"Tool: `{trace.get('tool_name')}`"
            )

            st.markdown(
                "**Arguments**"
            )

            st.json(
                trace.get(
                    "arguments",
                    {},
                )
            )

            st.markdown(
                "**Result**"
            )

            render_trace_result(
                trace.get(
                    "result"
                )
            )

            st.divider()


# ---------------------------------------------------------------------------
# Run Analysis
# ---------------------------------------------------------------------------

def run_issue_analysis(
    repository_path: str,
    github_repository: str,
    issue_number: int,
) -> None:
    """Request an Issue analysis from FastAPI."""

    try:
        with st.spinner(
            "Agent is reading the GitHub Issue "
            "and analyzing the local repository..."
        ):
            response = (
                api_client.run_analysis(
                    repository_path=repository_path,
                    github_repository=github_repository,
                    issue_number=issue_number,
                )
            )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    except Exception as exc:
        st.error(
            f"Unexpected frontend error: {exc}"
        )
        return

    try:
        report = (
            AnalysisReport.model_validate(
                response["report"]
            )
        )

    except Exception as exc:
        st.error(
            "Backend returned an invalid "
            f"analysis report: {exc}"
        )
        return

    st.session_state.analysis_report = (
        report
    )

    st.session_state.agent_traces = (
        response.get(
            "traces",
            [],
        )
    )

    st.session_state.analysis_context = {
        "github_owner": response[
            "github_owner"
        ],
        "github_repo": response[
            "github_repo"
        ],
        "issue_number": response[
            "issue_number"
        ],
        "issue_title": response[
            "issue_title"
        ],
    }

    st.session_state.saved_analysis_id = None

    st.session_state.tasks_created = False

    st.success(
        "Analysis completed."
    )


# ---------------------------------------------------------------------------
# Save / Create Tasks
# ---------------------------------------------------------------------------

def build_current_analysis_request(
) -> dict[str, Any] | None:
    """Build API payload for the current analysis."""

    report = (
        st.session_state.analysis_report
    )

    context = (
        st.session_state.analysis_context
    )

    if report is None:
        return None

    if context is None:
        return None

    return {
        "github_owner": context[
            "github_owner"
        ],
        "github_repo": context[
            "github_repo"
        ],
        "issue_number": context[
            "issue_number"
        ],
        "issue_title": context[
            "issue_title"
        ],
        "report": report.model_dump(
            mode="json"
        ),
    }


def save_current_analysis() -> None:
    """Save the current analysis through FastAPI."""

    if (
        st.session_state.analysis_report
        is None
    ):
        st.warning(
            "Analyze an Issue before saving."
        )
        return

    if (
        st.session_state.saved_analysis_id
        is not None
    ):
        st.info(
            "This analysis has already been saved."
        )
        return

    request_data = (
        build_current_analysis_request()
    )

    if request_data is None:
        st.error(
            "Analysis context is missing."
        )
        return

    try:
        response = (
            api_client.save_analysis(
                request_data
            )
        )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    except Exception as exc:
        st.error(
            f"Unable to save analysis: {exc}"
        )
        return

    st.session_state.saved_analysis_id = (
        response["analysis_id"]
    )

    st.success(
        "Analysis saved successfully. "
        f"Analysis ID: "
        f"{response['analysis_id']}"
    )


def create_tasks_for_current_analysis() -> None:
    """Create development tasks from the current report."""

    analysis_id = (
        st.session_state.saved_analysis_id
    )

    if analysis_id is None:
        st.warning(
            "Save the analysis before "
            "creating tasks."
        )
        return

    if st.session_state.tasks_created:
        st.info(
            "Tasks have already been created "
            "for this analysis in this session."
        )
        return

    request_data = (
        build_current_analysis_request()
    )

    if request_data is None:
        st.error(
            "Analysis context is missing."
        )
        return

    try:
        response = (
            api_client.create_tasks(
                analysis_id=analysis_id,
                analysis_data=request_data,
            )
        )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    except Exception as exc:
        st.error(
            f"Unable to create tasks: {exc}"
        )
        return

    st.session_state.tasks_created = True

    st.success(
        f"Created "
        f"{response['created_count']} "
        "development tasks."
    )


def render_analysis_actions() -> None:
    """Render user-confirmed actions."""

    st.divider()

    st.subheader(
        "Actions"
    )

    save_column, task_column = (
        st.columns(2)
    )

    with save_column:
        if st.button(
            "Save Analysis",
            use_container_width=True,
        ):
            save_current_analysis()

    with task_column:
        if st.button(
            "Create Tasks",
            use_container_width=True,
        ):
            create_tasks_for_current_analysis()

    if (
        st.session_state.saved_analysis_id
        is not None
    ):
        st.caption(
            "Saved Analysis ID: "
            f"{st.session_state.saved_analysis_id}"
        )

    if st.session_state.tasks_created:
        st.caption(
            "Tasks have been created."
        )


# ---------------------------------------------------------------------------
# Issue Analysis Tab
# ---------------------------------------------------------------------------

def render_analysis_page() -> None:
    """Render the main GitHub Issue analysis workflow."""

    st.header(
        "Issue Analysis"
    )

    st.subheader(
        "Local Repository"
    )

    repository_path = st.text_input(
        "Repository Path",
        placeholder=(
            r"D:\project\my-python-project"
        ),
        help=(
            "Local clone of the repository. "
            "The Agent reads code from this path "
            "through the repository tool layer."
        ),
    )

    st.subheader(
        "GitHub Issue"
    )

    github_repository = st.text_input(
        "GitHub Repository",
        placeholder=(
            "owner/repository or "
            "https://github.com/owner/repository"
        ),
        help=(
            "Used by the backend to locate "
            "the GitHub Issue."
        ),
    )

    issue_number = st.number_input(
        "Issue Number",
        min_value=1,
        step=1,
        value=1,
    )

    analyze_clicked = st.button(
        "Analyze Issue",
        type="primary",
    )

    if analyze_clicked:
        if not repository_path.strip():
            st.error(
                "Please enter a local "
                "repository path."
            )

        elif not github_repository.strip():
            st.error(
                "Please enter a "
                "GitHub repository."
            )

        else:
            run_issue_analysis(
                repository_path=(
                    repository_path.strip()
                ),
                github_repository=(
                    github_repository.strip()
                ),
                issue_number=int(
                    issue_number
                ),
            )

    if (
        st.session_state.analysis_report
        is not None
    ):
        st.divider()

        context = (
            st.session_state.analysis_context
        )

        if context:
            st.caption(
                f"GitHub Issue: "
                f"{context['github_owner']}/"
                f"{context['github_repo']} "
                f"#{context['issue_number']} "
                f"— {context['issue_title']}"
            )

        render_report(
            st.session_state.analysis_report
        )

        render_agent_trace(
            st.session_state.agent_traces
        )

        render_analysis_actions()


# ---------------------------------------------------------------------------
# Analysis History
# ---------------------------------------------------------------------------

def load_history_analysis(
    analysis_id: int,
) -> None:
    """Load one historical analysis through FastAPI."""

    try:
        with st.spinner(
            "Loading saved analysis..."
        ):
            response = (
                api_client.get_analysis(
                    analysis_id
                )
            )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    except Exception as exc:
        st.error(
            f"Unable to load analysis: {exc}"
        )
        return

    try:
        report = (
            AnalysisReport.model_validate(
                response["report"]
            )
        )

    except Exception as exc:
        st.error(
            "Saved analysis contains "
            f"an invalid report: {exc}"
        )
        return

    st.session_state.history_report = (
        report
    )

    st.session_state.history_context = {
        "id": response[
            "id"
        ],
        "github_owner": response[
            "github_owner"
        ],
        "github_repo": response[
            "github_repo"
        ],
        "issue_number": response[
            "issue_number"
        ],
        "issue_title": response[
            "issue_title"
        ],
        "created_at": response[
            "created_at"
        ],
    }


def render_analysis_history() -> None:
    """Render saved analysis history."""

    st.header(
        "Analysis History"
    )

    st.caption(
        "Browse GitHub Issue analyses "
        "stored in SQLite."
    )

    try:
        analyses = (
            api_client.list_analyses()
        )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    except Exception as exc:
        st.error(
            f"Unable to load analysis "
            f"history: {exc}"
        )
        return

    if not analyses:
        st.info(
            "No saved analyses yet."
        )
        return

    st.write(
        f"Saved analyses: {len(analyses)}"
    )

    for analysis in analyses:
        title = (
            f"Analysis #{analysis['id']} · "
            f"{analysis['github_owner']}/"
            f"{analysis['github_repo']} "
            f"#{analysis['issue_number']} · "
            f"{analysis['issue_title']}"
        )

        with st.expander(
            title
        ):
            st.markdown(
                "**Repository:** "
                f"`{analysis['github_owner']}/"
                f"{analysis['github_repo']}`"
            )

            st.markdown(
                "**Issue:** "
                f"`#{analysis['issue_number']}`"
            )

            st.markdown(
                "**Issue Title:** "
                f"{analysis['issue_title']}"
            )

            st.markdown(
                "**Created At:** "
                f"`{analysis['created_at']}`"
            )

            if st.button(
                "View Analysis",
                key=(
                    f"view_analysis_"
                    f"{analysis['id']}"
                ),
            ):
                load_history_analysis(
                    analysis["id"]
                )

    history_report = (
        st.session_state.history_report
    )

    history_context = (
        st.session_state.history_context
    )

    if (
        history_report is not None
        and history_context is not None
    ):
        st.divider()

        st.caption(
            f"Viewing Analysis "
            f"#{history_context['id']} · "
            f"{history_context['github_owner']}/"
            f"{history_context['github_repo']} "
            f"#{history_context['issue_number']} "
            f"— {history_context['issue_title']}"
        )

        render_report(
            history_report
        )

        st.info(
            "This is a saved historical report. "
            "Agent execution traces are not "
            "currently persisted."
        )


# ---------------------------------------------------------------------------
# Task Board
# ---------------------------------------------------------------------------

def update_task_status(
    task_id: int,
    status: str,
) -> None:
    """Update one task through FastAPI."""

    try:
        api_client.update_task_status(
            task_id=task_id,
            status=status,
        )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    st.rerun()


def delete_task(
    task_id: int,
) -> None:
    """Delete one task."""

    try:
        api_client.delete_task(
            task_id
        )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    preview = (
        st.session_state.github_issue_preview
    )

    if (
        preview is not None
        and preview.get("task_id")
        == task_id
    ):
        st.session_state.github_issue_preview = None

    st.success(
        f"Task #{task_id} deleted."
    )

    st.rerun()


def preview_github_issue(
    task_id: int,
) -> None:
    """Load GitHub Issue preview."""

    try:
        preview = (
            api_client.preview_github_issue(
                task_id
            )
        )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    st.session_state.github_issue_preview = (
        preview
    )


def render_task_card(
    task: dict[str, Any],
) -> None:
    """Render one development task."""

    with st.container(
        border=True
    ):
        st.markdown(
            f"**{task['title']}**"
        )

        file_path = task.get(
            "file_path"
        )

        if file_path:
            st.code(
                file_path,
                language=None,
            )

        st.write(
            task["description"]
        )

        st.caption(
            f"Task #{task['id']} "
            f"· Analysis "
            f"#{task['analysis_id']}"
        )

        status_options = [
            "todo",
            "in_progress",
            "done",
        ]

        current_status = task.get(
            "status",
            "todo",
        )

        if current_status not in status_options:
            current_status = "todo"

        selected_status = st.selectbox(
            "Status",
            options=status_options,
            index=status_options.index(
                current_status
            ),
            key=(
                f"task_status_{task['id']}"
            ),
        )

        if selected_status != current_status:
            update_task_status(
                task_id=task["id"],
                status=selected_status,
            )

        preview_column, delete_column = (
            st.columns(2)
        )

        with preview_column:
            if st.button(
                "Preview GitHub Issue",
                key=(
                    f"preview_github_"
                    f"{task['id']}"
                ),
                use_container_width=True,
            ):
                preview_github_issue(
                    task["id"]
                )

        with delete_column:
            if st.button(
                "Delete Task",
                key=(
                    f"delete_task_"
                    f"{task['id']}"
                ),
                use_container_width=True,
            ):
                delete_task(
                    task["id"]
                )


def render_task_column(
    title: str,
    status: str,
    tasks: list[dict[str, Any]],
) -> None:
    """Render one Task Board column."""

    filtered_tasks = [
        task
        for task in tasks
        if task.get("status") == status
    ]

    st.subheader(
        f"{title} ({len(filtered_tasks)})"
    )

    if not filtered_tasks:
        st.caption(
            "No tasks."
        )
        return

    for task in filtered_tasks:
        render_task_card(
            task
        )


def render_github_issue_preview() -> None:
    """Render GitHub Issue confirmation UI."""

    preview = (
        st.session_state.github_issue_preview
    )

    if preview is None:
        return

    st.divider()

    st.header(
        "GitHub Issue Preview"
    )

    st.warning(
        "Nothing has been written to GitHub yet. "
        "Review the content before creating it."
    )

    st.markdown(
        "**Target Repository:** "
        f"`{preview['github_owner']}/"
        f"{preview['github_repo']}`"
    )

    st.markdown(
        "**Source Task:** "
        f"`#{preview['task_id']}`"
    )

    title = st.text_input(
        "GitHub Issue Title",
        value=preview["title"],
        key="github_issue_preview_title",
    )

    body = st.text_area(
        "GitHub Issue Description",
        value=preview["body"],
        height=400,
        key="github_issue_preview_body",
    )

    cancel_column, create_column = (
        st.columns(2)
    )

    with cancel_column:
        if st.button(
            "Cancel",
            use_container_width=True,
        ):
            st.session_state.github_issue_preview = None

            st.rerun()

    with create_column:
        if st.button(
            "Create GitHub Issue",
            type="primary",
            use_container_width=True,
        ):
            if not title.strip():
                st.error(
                    "GitHub Issue title "
                    "cannot be empty."
                )
                return

            try:
                result = (
                    api_client.create_github_issue(
                        task_id=preview[
                            "task_id"
                        ],
                        title=title.strip(),
                        body=body.strip(),
                    )
                )

            except APIClientError as exc:
                st.error(
                    str(exc)
                )
                return

            st.success(
                "GitHub Issue created successfully."
            )

            st.markdown(
                f"Created Issue "
                f"**#{result['number']}** — "
                f"{result['title']}"
            )

            st.link_button(
                "Open GitHub Issue",
                result["html_url"],
            )

            st.session_state.github_issue_preview = None


def render_task_board() -> None:
    """Render tasks grouped by source analysis."""

    st.header(
        "Task Board"
    )

    st.caption(
        "Development tasks generated "
        "from Agent modification plans."
    )

    # --------------------------------------------------
    # Load saved analyses
    # --------------------------------------------------

    try:
        analyses = (
            api_client.list_analyses()
        )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    if not analyses:
        st.info(
            "No saved analyses yet. "
            "Analyze and save an Issue first."
        )
        return

    # --------------------------------------------------
    # Analysis selector
    # --------------------------------------------------

    analysis_map = {
        analysis["id"]: analysis
        for analysis in analyses
    }

    analysis_ids = list(
        analysis_map.keys()
    )

    selected_analysis_id = st.selectbox(
        "Analysis",
        options=analysis_ids,
        format_func=lambda analysis_id: (
            f"#{analysis_id} · "
            f"{analysis_map[analysis_id]['github_owner']}/"
            f"{analysis_map[analysis_id]['github_repo']} · "
            f"Issue "
            f"#{analysis_map[analysis_id]['issue_number']} · "
            f"{analysis_map[analysis_id]['issue_title']}"
        ),
    )

    selected_analysis = (
        analysis_map[
            selected_analysis_id
        ]
    )

    # --------------------------------------------------
    # Analysis information
    # --------------------------------------------------

    info_column_1, info_column_2 = (
        st.columns(2)
    )

    with info_column_1:
        st.markdown(
            "**Repository**"
        )

        st.code(
            (
                f"{selected_analysis['github_owner']}/"
                f"{selected_analysis['github_repo']}"
            ),
            language=None,
        )

    with info_column_2:
        st.markdown(
            "**Source Issue**"
        )

        st.write(
            f"#{selected_analysis['issue_number']} "
            f"— {selected_analysis['issue_title']}"
        )

    # --------------------------------------------------
    # Load only tasks for selected analysis
    # --------------------------------------------------

    try:
        tasks = api_client.list_tasks(
            analysis_id=selected_analysis_id
        )

    except APIClientError as exc:
        st.error(
            str(exc)
        )
        return

    st.markdown(
        f"**Tasks: {len(tasks)}**"
    )

    # --------------------------------------------------
    # Cleanup
    # --------------------------------------------------

    if tasks:
        with st.expander(
            "Task Management"
        ):
            st.warning(
                "Deleting tasks only removes them "
                "from this application's database. "
                "It does not modify local source code "
                "or delete GitHub Issues."
            )

            confirm_cleanup = st.checkbox(
                (
                    "I understand and want to delete "
                    "all tasks for this analysis."
                ),
                key=(
                    f"confirm_cleanup_"
                    f"{selected_analysis_id}"
                ),
            )

            if st.button(
                "Delete All Tasks for This Analysis",
                disabled=not confirm_cleanup,
                key=(
                    f"delete_analysis_tasks_"
                    f"{selected_analysis_id}"
                ),
            ):
                try:
                    result = (
                        api_client
                        .delete_tasks_by_analysis(
                            selected_analysis_id
                        )
                    )

                except APIClientError as exc:
                    st.error(
                        str(exc)
                    )
                    return

                st.session_state.github_issue_preview = None

                st.success(
                    f"Deleted "
                    f"{result['deleted_count']} tasks."
                )

                st.rerun()

    # --------------------------------------------------
    # Empty analysis
    # --------------------------------------------------

    if not tasks:
        st.info(
            "This analysis currently has no tasks."
        )

        st.caption(
            "Go to Issue Analysis, load or create "
            "an analysis, then use Create Tasks."
        )

        return

    # --------------------------------------------------
    # Board
    # --------------------------------------------------

    st.divider()

    todo_column, progress_column, done_column = (
        st.columns(3)
    )

    with todo_column:
        render_task_column(
            title="Todo",
            status="todo",
            tasks=tasks,
        )

    with progress_column:
        render_task_column(
            title="In Progress",
            status="in_progress",
            tasks=tasks,
        )

    with done_column:
        render_task_column(
            title="Done",
            status="done",
            tasks=tasks,
        )

    # --------------------------------------------------
    # GitHub Issue preview
    # --------------------------------------------------

    render_github_issue_preview()



# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the Streamlit frontend."""

    initialize_session_state()

    st.title(
        "GitHub Issue Analysis Agent"
    )

    st.caption(
        "Analyze GitHub Issues against "
        "a local Python repository, "
        "inspect Agent tool calls, "
        "save reports, and manage "
        "development tasks."
    )

    st.caption(
        f"FastAPI Backend: {BACKEND_URL}"
    )

    (
        analysis_tab,
        history_tab,
        tasks_tab,
    ) = st.tabs(
        [
            "Issue Analysis",
            "Analysis History",
            "Task Board",
        ]
    )

    with analysis_tab:
        render_analysis_page()

    with history_tab:
        render_analysis_history()

    with tasks_tab:
        render_task_board()


if __name__ == "__main__":
    main()
