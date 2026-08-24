from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import Mock

from app.models.analysis import (
    AnalysisReport,
    RelatedFile,
)
from app.services.analysis_service import (
    AnalysisService,
)


def build_report() -> AnalysisReport:
    return AnalysisReport(
        issue_summary=(
            "Order lookup does not return "
            "a consistent business error."
        ),
        related_files=[
            RelatedFile(
                path="backend/orders.py",
                reason=(
                    "Contains order lookup logic."
                ),
            )
        ],
        possible_causes=[],
        modification_plan=[],
        test_plan=[],
        risks=[],
    )


def test_save_analysis() -> None:
    repository = Mock()

    expected_record = SimpleNamespace(
        id=1
    )

    repository.create.return_value = (
        expected_record
    )

    service = AnalysisService(
        repository=repository
    )

    report = build_report()

    result = service.save_analysis(
        github_owner="test",
        github_repo="repo",
        issue_number=2,
        issue_title="Order lookup error",
        report=report,
    )

    assert result is expected_record

    repository.create.assert_called_once()

    kwargs = repository.create.call_args.kwargs

    assert kwargs["github_owner"] == "test"
    assert kwargs["github_repo"] == "repo"
    assert kwargs["issue_number"] == 2
    assert kwargs["issue_title"] == (
        "Order lookup error"
    )

    report_data = json.loads(
        kwargs["report_json"]
    )

    assert report_data["issue_summary"] == (
        "Order lookup does not return "
        "a consistent business error."
    )

    assert (
        report_data["related_files"][0]["path"]
        == "backend/orders.py"
    )


def test_list_analyses() -> None:
    repository = Mock()

    expected_records = [
        SimpleNamespace(id=2),
        SimpleNamespace(id=1),
    ]

    repository.list_all.return_value = (
        expected_records
    )

    service = AnalysisService(
        repository=repository
    )

    result = service.list_analyses()

    assert result == expected_records

    repository.list_all.assert_called_once_with()


def test_get_analysis() -> None:
    repository = Mock()

    expected_record = SimpleNamespace(
        id=7
    )

    repository.get_by_id.return_value = (
        expected_record
    )

    service = AnalysisService(
        repository=repository
    )

    result = service.get_analysis(
        analysis_id=7
    )

    assert result is expected_record

    repository.get_by_id.assert_called_once_with(
        7
    )


def test_get_missing_analysis_returns_none() -> None:
    repository = Mock()

    repository.get_by_id.return_value = None

    service = AnalysisService(
        repository=repository
    )

    result = service.get_analysis(
        analysis_id=999
    )

    assert result is None
