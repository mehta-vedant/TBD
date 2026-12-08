"""Runnable v1 platform core, isolated from the legacy CrewAI application."""

import os
from contextlib import asynccontextmanager
from collections.abc import Callable

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.v1.runs import create_runs_router
from persistence.database import create_session_factory
from persistence.models import Base
from persistence.run_repository import RunRepository
from rules.approved_profiles import bootstrap_approved_profiles
from storage.local_artifact_store import LocalArtifactStore


def _cors_origins() -> list[str]:
    return [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
        if origin.strip()
    ]


def create_app(
    *,
    database_url: str | None = None,
    auto_create_schema: bool | None = None,
    artifact_storage_dir: str | None = None,
    dispatch_run: Callable[[str], object] | None = None,
) -> FastAPI:
    """Create the v1 API without importing the legacy in-process pipeline."""
    configured_database_url = database_url or os.getenv(
        "DATABASE_URL", "sqlite:///./agent_paperpal.db"
    )
    create_schema = (
        auto_create_schema
        if auto_create_schema is not None
        else os.getenv("AUTO_CREATE_SCHEMA", "false").lower() == "true"
    )
    session_factory, engine = create_session_factory(configured_database_url)
    artifact_store = LocalArtifactStore(
        artifact_storage_dir or os.getenv("ARTIFACT_STORAGE_DIR", "./artifacts")
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if create_schema:
            Base.metadata.create_all(engine)
        bootstrap_approved_profiles(app.state.run_repository)
        yield
        engine.dispose()

    app = FastAPI(
        title="Agent PaperPal Platform API",
        description="Durable, auditable manuscript-preparation workflow API.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.run_repository = RunRepository(session_factory)
    app.include_router(
        create_runs_router(
            app.state.run_repository,
            artifact_store=artifact_store,
            dispatch_run=dispatch_run,
        )
    )

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "agent-paperpal-platform-core"}

    return app


def _dispatch_to_worker(run_id: str) -> object:
    from worker import process_run

    return process_run.delay(run_id)


app = create_app(dispatch_run=_dispatch_to_worker)
