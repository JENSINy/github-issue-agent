from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.database.database import Base


def utc_now() -> datetime:
    """Return current UTC datetime."""

    return datetime.now(
        timezone.utc
    )


class AnalysisRecord(Base):
    """Persisted Issue analysis."""

    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    github_owner: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    github_repo: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    issue_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    issue_title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    report_json: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    tasks: Mapped[list["TaskRecord"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
    )


class TaskRecord(Base):
    """Development task generated from an analysis."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id"),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    file_path: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="todo",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    analysis: Mapped[AnalysisRecord] = relationship(
        back_populates="tasks"
    )
