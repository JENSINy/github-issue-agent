from __future__ import annotations

from app.database.models import TaskRecord
from app.models.analysis import AnalysisReport
from app.repositories.task_repository import (
    TaskRepository,
)


class TaskService:
    """Application service for development tasks."""

    VALID_STATUSES = {
        "todo",
        "in_progress",
        "done",
    }

    def __init__(
        self,
        repository: TaskRepository,
    ) -> None:
        self.repository = repository

    def create_tasks_from_report(
        self,
        analysis_id: int,
        report: AnalysisReport,
    ) -> list[TaskRecord]:
        """
        Convert modification plan steps
        into development tasks.

        An analysis may generate tasks only once
        unless its previous tasks were deleted.
        """

        if self.repository.has_tasks_for_analysis(
            analysis_id
        ):
            return []

        tasks: list[TaskRecord] = []

        for step in report.modification_plan:
            task = self.repository.create(
                analysis_id=analysis_id,
                title=step.action,
                description=step.details,
                file_path=step.file,
                status="todo",
            )

            tasks.append(task)

        return tasks

    def get_task(
        self,
        task_id: int,
    ) -> TaskRecord | None:
        """Return one development task."""

        return self.repository.get_by_id(
            task_id
        )

    def list_tasks(
        self,
    ) -> list[TaskRecord]:
        """Return all development tasks."""

        return self.repository.list_all()

    def list_tasks_by_analysis(
        self,
        analysis_id: int,
    ) -> list[TaskRecord]:
        """Return tasks for one analysis."""

        return self.repository.list_by_analysis(
            analysis_id
        )

    def update_task_status(
        self,
        task_id: int,
        status: str,
    ) -> TaskRecord | None:
        """Update one task status."""

        if status not in self.VALID_STATUSES:
            raise ValueError(
                f"Invalid task status: {status}"
            )

        return self.repository.update_status(
            task_id=task_id,
            status=status,
        )

    def delete_task(
            self,
            task_id: int,
    ) -> bool:
        """Delete one development task."""

        return self.repository.delete(
            task_id=task_id
        )

    def delete_tasks_by_analysis(
            self,
            analysis_id: int,
    ) -> int:
        """Delete all tasks from one analysis."""

        return self.repository.delete_by_analysis(
            analysis_id=analysis_id
        )

