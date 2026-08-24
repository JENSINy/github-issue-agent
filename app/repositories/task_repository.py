from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import TaskRecord


class TaskRepository:
    """Database operations for development tasks."""

    def __init__(
        self,
        session: Session,
    ) -> None:
        self.session = session

    def create(
        self,
        analysis_id: int,
        title: str,
        description: str,
        file_path: str,
        status: str = "todo",
    ) -> TaskRecord:
        """Create one development task."""

        task = TaskRecord(
            analysis_id=analysis_id,
            title=title,
            description=description,
            file_path=file_path,
            status=status,
        )

        self.session.add(task)
        self.session.commit()
        self.session.refresh(task)

        return task

    def get_by_id(
        self,
        task_id: int,
    ) -> TaskRecord | None:
        """Return one task by primary key."""

        return self.session.get(
            TaskRecord,
            task_id,
        )

    def list_all(
        self,
    ) -> list[TaskRecord]:
        """Return all tasks."""

        statement = (
            select(TaskRecord)
            .order_by(TaskRecord.id.desc())
        )

        result = self.session.scalars(
            statement
        )

        return list(result)

    def list_by_analysis(
        self,
        analysis_id: int,
    ) -> list[TaskRecord]:
        """Return tasks belonging to one analysis."""

        statement = (
            select(TaskRecord)
            .where(
                TaskRecord.analysis_id
                == analysis_id
            )
            .order_by(TaskRecord.id.asc())
        )

        result = self.session.scalars(
            statement
        )

        return list(result)

    def has_tasks_for_analysis(
        self,
        analysis_id: int,
    ) -> bool:
        """
        Return True when an analysis
        already has generated tasks.
        """

        statement = (
            select(TaskRecord.id)
            .where(
                TaskRecord.analysis_id
                == analysis_id
            )
            .limit(1)
        )

        task_id = self.session.scalar(
            statement
        )

        return task_id is not None

    def update_status(
        self,
        task_id: int,
        status: str,
    ) -> TaskRecord | None:
        """Update one task status."""

        task = self.get_by_id(
            task_id
        )

        if task is None:
            return None

        task.status = status

        self.session.commit()
        self.session.refresh(task)

        return task

    def delete(
        self,
        task_id: int,
    ) -> bool:
        """Delete one task."""

        task = self.get_by_id(
            task_id
        )

        if task is None:
            return False

        self.session.delete(task)
        self.session.commit()

        return True

    def delete_by_analysis(
        self,
        analysis_id: int,
    ) -> int:
        """
        Delete every task generated
        from one analysis.

        Returns the number of deleted tasks.
        """

        tasks = self.list_by_analysis(
            analysis_id
        )

        if not tasks:
            return 0

        for task in tasks:
            self.session.delete(task)

        self.session.commit()

        return len(tasks)
