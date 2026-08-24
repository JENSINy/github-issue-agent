from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException

from app.agent.issue_agent import AgentExecutionError
from app.api.schemas import (
    AgentTraceResponse,
    AnalysisDetailResponse,
    AnalysisListItemResponse,
    CreateTasksResponse,
    RunAnalysisRequest,
    RunAnalysisResponse,
    SaveAnalysisRequest,
    SaveAnalysisResponse,
)
from app.core.container import (
    create_analysis_service,
    create_issue_analysis_agent,
    create_task_service,
)
from app.models.analysis import AnalysisReport
from app.services.github_service import GitHubAPIError
from app.services.repo_service import RepositoryAccessError
from app.utils.github_utils import parse_github_repository


router = APIRouter(
    prefix="/api/analyses",
    tags=["analyses"],
)


def extract_issue_from_traces(
    traces: list,
) -> dict | None:
    """Find the result returned by read_issue."""

    for trace in traces:
        if trace.tool_name != "read_issue":
            continue

        if isinstance(
            trace.result,
            dict,
        ):
            return trace.result

    return None


@router.post(
    "/run",
    response_model=RunAnalysisResponse,
)
async def run_analysis(
    request: RunAnalysisRequest,
) -> RunAnalysisResponse:
    """
    Run the GitHub Issue Analysis Agent.

    The local repository is used for code analysis.
    The GitHub repository identifies where the Issue lives.
    """

    try:
        github_owner, github_repo = (
            parse_github_repository(
                request.github_repository
            )
        )

        agent = create_issue_analysis_agent(
            repo_path=request.repository_path,
            github_owner=github_owner,
            github_repo=github_repo,
        )

        report = await agent.analyze(
            f"""
Analyze GitHub Issue #{request.issue_number}.

First read the Issue using the read_issue tool.

Then inspect the local repository.

Identify relevant files,
possible root causes,
repository evidence,
recommended code changes,
required tests,
and risks or uncertainties.
""".strip()
        )

        issue_data = extract_issue_from_traces(
            agent.traces
        )

        issue_title = (
            issue_data.get(
                "title",
                "Unknown Issue",
            )
            if issue_data
            else "Unknown Issue"
        )

        trace_responses = [
            AgentTraceResponse(
                step=trace.step,
                tool_name=trace.tool_name,
                arguments=trace.arguments,
                result=trace.result,
            )
            for trace in agent.traces
        ]

        return RunAnalysisResponse(
            github_owner=github_owner,
            github_repo=github_repo,
            issue_number=request.issue_number,
            issue_title=issue_title,
            report=report,
            traces=trace_responses,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except RepositoryAccessError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except GitHubAPIError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    except AgentExecutionError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc


@router.post(
    "",
    response_model=SaveAnalysisResponse,
)
def save_analysis(
    request: SaveAnalysisRequest,
) -> SaveAnalysisResponse:
    """Persist one structured AnalysisReport."""

    try:
        service = create_analysis_service()

        record = service.save_analysis(
            github_owner=request.github_owner,
            github_repo=request.github_repo,
            issue_number=request.issue_number,
            issue_title=request.issue_title,
            report=request.report,
        )

        return SaveAnalysisResponse(
            analysis_id=record.id
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[AnalysisListItemResponse],
)
def list_analyses() -> list[AnalysisListItemResponse]:
    """Return saved analysis history."""

    try:
        service = create_analysis_service()

        records = service.list_analyses()

        return [
            AnalysisListItemResponse(
                id=record.id,
                github_owner=record.github_owner,
                github_repo=record.github_repo,
                issue_number=record.issue_number,
                issue_title=record.issue_title,
                created_at=record.created_at,
            )
            for record in records
        ]

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc


@router.get(
    "/{analysis_id}",
    response_model=AnalysisDetailResponse,
)
def get_analysis(
    analysis_id: int,
) -> AnalysisDetailResponse:
    """Return one saved analysis."""

    try:
        service = create_analysis_service()

        record = service.get_analysis(
            analysis_id
        )

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Analysis not found.",
            )

        report_data = json.loads(
            record.report_json
        )

        report = AnalysisReport.model_validate(
            report_data
        )

        return AnalysisDetailResponse(
            id=record.id,
            github_owner=record.github_owner,
            github_repo=record.github_repo,
            issue_number=record.issue_number,
            issue_title=record.issue_title,
            created_at=record.created_at,
            report=report,
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc


@router.post(
    "/{analysis_id}/tasks",
    response_model=CreateTasksResponse,
)
def create_tasks(
    analysis_id: int,
    request: SaveAnalysisRequest,
) -> CreateTasksResponse:
    """Create development tasks from an AnalysisReport."""

    try:
        analysis_service = (
            create_analysis_service()
        )

        analysis = (
            analysis_service.get_analysis(
                analysis_id
            )
        )

        if analysis is None:
            raise HTTPException(
                status_code=404,
                detail="Analysis not found.",
            )

        task_service = (
            create_task_service()
        )

        tasks = (
            task_service.create_tasks_from_report(
                analysis_id=analysis_id,
                report=request.report,
            )
        )

        return CreateTasksResponse(
            created_count=len(tasks)
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc
