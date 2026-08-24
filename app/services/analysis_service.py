from __future__ import annotations

import json

from app.database.models import AnalysisRecord
from app.models.analysis import AnalysisReport
from app.repositories.analysis_repository import (
    AnalysisRepository,
)


class AnalysisService:
    """Application service for analysis persistence."""

    def __init__(
        self,
        repository: AnalysisRepository,
    ) -> None:
        self.repository = repository

    def save_analysis(
        self,
        github_owner: str,
        github_repo: str,
        issue_number: int,
        issue_title: str,
        report: AnalysisReport,
    ) -> AnalysisRecord:
        """Persist one structured analysis report."""

        report_json = json.dumps(
            report.model_dump(
                mode="json"
            ),
            ensure_ascii=False,
        )

        return self.repository.create(
            github_owner=github_owner,
            github_repo=github_repo,
            issue_number=issue_number,
            issue_title=issue_title,
            report_json=report_json,
        )

    def list_analyses(
        self,
    ) -> list[AnalysisRecord]:
        """Return saved analyses newest first."""

        return self.repository.list_all()

    def get_analysis(
        self,
        analysis_id: int,
    ) -> AnalysisRecord | None:
        """Return one saved analysis."""

        return self.repository.get_by_id(
            analysis_id
        )
