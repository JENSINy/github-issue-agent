from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.models.analysis import (
    AnalysisReport,
    ModificationStep,
)
from app.services.task_service import (
    TaskService,
)


def build_report() -> AnalysisReport:
    return AnalysisReport(
        issue_summary="Order lookup error handling.",
        related_files=[],
        possible_causes=[],
        modification_plan=[
            ModificationStep(
                order=1,
                file="backend/orders.py",
                action="Improve order lookup errors",
                details=(
                    "Return a clear business error "
                    "when the order does not exist."
                ),
            ),
            ModificationStep(
                order=2,
                file="backend/routers/chat.py",
                action="Normalize API error handling",
                details=(
                    "Convert service errors into "
                    "consistent API responses."
                ),
            ),
        ],
        test_plan=[],
        risks=[],
    )


def test_create_tasks_from_report() -> None:
    repository = Mock()

    repository.has_tasks_for_analysis.return_value = (
        False
    )

    repository.create.side_effect = [
        SimpleNamespace(id=1),
        SimpleNamespace(id=2),
    ]

    service = TaskService(
        repository=repository
    )

    tasks = service.create_tasks_from_report(
        analysis_id=5,
        report=build_report(),
    )

    assert len(tasks) == 2

    assert repository.create.call_count == 2

    first_call = (
        repository.create.call_args_list[0]
    )

    assert first_call.kwargs["analysis_id"] == 5

    assert (
        first_call.kwargs["file_path"]
        == "backend/orders.py"
    )

    assert first_call.kwargs["status"] == "todo"


def test_existing_analysis_does_not_duplicate_tasks() -> None:
    repository = Mock()

    repository.has_tasks_for_analysis.return_value = (
        True
    )

    service = TaskService(
        repository=repository
    )

    tasks = service.create_tasks_from_report(
        analysis_id=5,
        report=build_report(),
    )

    assert tasks == []

    repository.create.assert_not_called()


def test_update_task_status() -> None:
    repository = Mock()

    expected_task = SimpleNamespace(
        id=1,
        status="done",
    )

    repository.update_status.return_value = (
        expected_task
    )

    service = TaskService(
        repository=repository
    )

    result = service.update_task_status(
        task_id=1,
        status="done",
    )

    assert result is expected_task

    repository.update_status.assert_called_once_with(
        task_id=1,
        status="done",
    )


def test_invalid_task_status_is_rejected() -> None:
    repository = Mock()

    service = TaskService(
        repository=repository
    )

    with pytest.raises(
        ValueError,
        match="Invalid task status",
    ):
        service.update_task_status(
            task_id=1,
            status="deleted",
        )

    repository.update_status.assert_not_called()


def test_delete_task() -> None:
    repository = Mock()

    repository.delete.return_value = True

    service = TaskService(
        repository=repository
    )

    result = service.delete_task(
        task_id=10
    )

    assert result is True

    repository.delete.assert_called_once_with(
        task_id=10
    )


def test_delete_tasks_by_analysis() -> None:
    repository = Mock()

    repository.delete_by_analysis.return_value = 6

    service = TaskService(
        repository=repository
    )

    result = service.delete_tasks_by_analysis(
        analysis_id=4
    )

    assert result == 6

    repository.delete_by_analysis.assert_called_once_with(
        analysis_id=4
    )

