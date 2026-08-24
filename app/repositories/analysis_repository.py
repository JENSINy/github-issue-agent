from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import AnalysisRecord


class AnalysisRepository:
    """Database operations for saved Issue analyses."""

    def __init__(
        self,
        session: Session,
    ) -> None:
        self.session = session

    def create(
        self,
        github_owner: str,
        github_repo: str,
        issue_number: int,
        issue_title: str,
        report_json: str,
    ) -> AnalysisRecord:
        """Persist a new analysis record."""

        record = AnalysisRecord(
            github_owner=github_owner,
            github_repo=github_repo,
            issue_number=issue_number,
            issue_title=issue_title,
            report_json=report_json,
        )

        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)

        return record

    def get_by_id(
        self,
        analysis_id: int,
    ) -> AnalysisRecord | None:
        """Return one analysis by primary key."""

        return self.session.get(
            AnalysisRecord,
            analysis_id,
        )

    def list_all(
        self,
    ) -> list[AnalysisRecord]:
        """Return saved analyses newest first."""

        statement = (
            select(AnalysisRecord)
            .order_by(
                AnalysisRecord.created_at.desc()
            )
        )

        result = self.session.scalars(
            statement
        )

        return list(result)
