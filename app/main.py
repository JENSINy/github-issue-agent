from __future__ import annotations

from fastapi import FastAPI

from app.api.routers.analyses import (
    router as analyses_router,
)
from app.api.routers.tasks import (
    router as tasks_router,
)
from app.database.database import create_database


def create_app() -> FastAPI:
    """Create the FastAPI application."""

    create_database()

    application = FastAPI(
        title="GitHub Issue Analysis Agent API",
        description=(
            "Backend API for GitHub Issue analysis, "
            "task planning, and persistence."
        ),
        version="0.1.0",
    )

    application.include_router(
        analyses_router
    )

    application.include_router(
        tasks_router
    )

    return application


app = create_app()


@app.get("/health")
def health_check() -> dict[str, str]:
    """Simple service health check."""

    return {
        "status": "ok"
    }
