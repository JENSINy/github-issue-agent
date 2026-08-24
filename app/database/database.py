from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

DATABASE_PATH = (
    DATA_DIR / "github_issue_agent.db"
)

DATABASE_URL = (
    f"sqlite:///{DATABASE_PATH.as_posix()}"
)


class Base(DeclarativeBase):
    """Base class for SQLAlchemy ORM models."""


engine = create_engine(
    DATABASE_URL,
    echo=False,
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def create_database() -> None:
    """Create all database tables."""

    from app.database import models

    Base.metadata.create_all(
        bind=engine
    )


def get_session() -> Session:
    """Create a new database session."""

    return SessionLocal()
