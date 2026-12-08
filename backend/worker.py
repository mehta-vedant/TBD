"""Celery worker that runs the bounded, deterministic pilot workflow."""

import os

from celery import Celery

from persistence.database import create_session_factory
from persistence.run_repository import RunRepository
from storage.local_artifact_store import LocalArtifactStore
from workflow.deterministic_formatter import format_docx, verify_docx


celery_app = Celery(
    "agent_paperpal",
    broker=os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/1"),
)
celery_app.conf.update(task_track_started=True, task_serializer="json", accept_content=["json"])


def _repository() -> RunRepository:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./agent_paperpal.db")
    session_factory, _ = create_session_factory(database_url)
    return RunRepository(session_factory)


def _artifact_store() -> LocalArtifactStore:
    return LocalArtifactStore(os.getenv("ARTIFACT_STORAGE_DIR", "./artifacts"))


@celery_app.task(name="agent_paperpal.process_run")
def process_run(run_id: str) -> dict:
    """Execute one evidence-preserving formatting run after it is durably queued."""
    repository = _repository()
    artifact_store = _artifact_store()
    run = repository.transition(
        run_id=run_id,
        target_status="running",
        stage="workflow",
        event_type="worker_started",
    )
    profile = repository.get_approved_rule_profile(run.rule_set_id)
    if profile is None:
        repository.transition(
            run_id=run_id,
            target_status="failed",
            stage="workflow",
            event_type="approved_profile_missing",
        )
        raise RuntimeError(f"Approved profile '{run.rule_set_id}' is unavailable.")

    try:
        source = artifact_store.read(run.source_object_key)
        formatted = format_docx(source, profile.rules)
        output_key = artifact_store.write_formatted_document(run_id=run_id, content=formatted)
        report = verify_docx(formatted, profile.rules)
        completed = repository.complete_verification(
            run_id=run_id,
            formatted_object_key=output_key,
            verification_report=report,
            compliance_score=report["compliance_score"],
            verification_coverage=report["coverage"],
        )
        return {"run_id": completed.run_id, "status": completed.status}
    except Exception:
        repository.transition(
            run_id=run_id,
            target_status="failed",
            stage="workflow",
            event_type="worker_failed",
        )
        raise
