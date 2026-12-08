"""Create immutable manuscript-preparation runs."""

import hashlib
from collections.abc import Callable
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response

from domain.docx_validation import InvalidDocxError, validate_docx_bytes
from persistence.run_repository import RunRepository
from storage.local_artifact_store import LocalArtifactStore


MAX_DOCX_BYTES = 10 * 1024 * 1024


def create_runs_router(
    repository: RunRepository,
    *,
    artifact_store: LocalArtifactStore,
    dispatch_run: Callable[[str], object] | None = None,
) -> APIRouter:
    """Build the run API with its persistence dependency supplied by the application."""
    router = APIRouter(prefix="/v1", tags=["runs"])

    def serialize_run(run, *, include_events: bool = False) -> dict:
        payload = {
            "run_id": run.run_id,
            "status": run.status,
            "journal_profile_id": run.journal_profile_id,
            "rule_set_id": run.rule_set_id,
            "source_sha256": run.source_sha256,
            "source_object_key": run.source_object_key,
            "source_byte_size": run.source_byte_size,
            "article_type": run.article_type,
            "submission_stage": run.submission_stage,
            "rule_snapshot_sha256": run.rule_snapshot_sha256,
            "formatted_object_key": run.formatted_object_key,
            "verification_report": run.verification_report,
            "compliance_score": run.compliance_score,
            "verification_coverage": run.verification_coverage,
        }
        if include_events:
            payload["events"] = [
                {
                    "sequence": event.sequence,
                    "stage": event.stage,
                    "event_type": event.event_type,
                    "created_at": event.created_at.isoformat(),
                }
                for event in repository.list_events(run.run_id)
            ]
        return payload

    @router.get("/rule-profiles", tags=["rule profiles"])
    def list_rule_profiles() -> list[dict]:
        return [
            {
                "rule_set_id": profile.rule_set_id,
                "profile_key": profile.profile_key,
                "display_name": profile.display_name,
                "rules_sha256": profile.rules_sha256,
                "source_url": profile.source_url,
            }
            for profile in repository.list_approved_rule_profiles()
        ]

    @router.post("/runs", status_code=status.HTTP_201_CREATED)
    async def create_run(
        file: UploadFile = File(...),
        journal_profile_id: str = Form(...),
        rule_set_id: str = Form(...),
        article_type: str = Form(...),
        submission_stage: str = Form(...),
    ) -> dict:
        if not file.filename or not file.filename.lower().endswith(".docx"):
            raise HTTPException(status_code=415, detail="Only .docx files are supported in the pilot.")

        source_bytes = await file.read()
        if not source_bytes:
            raise HTTPException(status_code=422, detail="The uploaded DOCX is empty.")
        if len(source_bytes) > MAX_DOCX_BYTES:
            raise HTTPException(status_code=413, detail="The uploaded DOCX exceeds the 10 MiB pilot limit.")
        try:
            validate_docx_bytes(source_bytes)
        except InvalidDocxError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        values = {
            "journal_profile_id": journal_profile_id,
            "rule_set_id": rule_set_id,
            "article_type": article_type,
            "submission_stage": submission_stage,
        }
        if any(not value.strip() for value in values.values()):
            raise HTTPException(status_code=422, detail="Submission context fields cannot be blank.")

        rule_profile = repository.get_approved_rule_profile(rule_set_id)
        if rule_profile is None or rule_profile.profile_key != journal_profile_id:
            raise HTTPException(
                status_code=422,
                detail="The selected rule profile is not an approved profile for this journal.",
            )

        run_id = f"run_{uuid4().hex}"
        source_sha256 = hashlib.sha256(source_bytes).hexdigest()
        try:
            source_object_key = artifact_store.write_source(run_id=run_id, content=source_bytes)
        except OSError as exc:
            raise HTTPException(
                status_code=503,
                detail="Artifact storage is temporarily unavailable; the run was not created.",
            ) from exc
        try:
            run = repository.create_run(
                run_id=run_id,
                source_sha256=source_sha256,
                source_object_key=source_object_key,
                source_byte_size=len(source_bytes),
                rule_snapshot_sha256=rule_profile.rules_sha256,
                **values,
            )
        except Exception:
            artifact_store.delete(source_object_key)
            raise
        if dispatch_run is not None:
            run = repository.transition(
                run_id=run.run_id,
                target_status="queued",
                stage="dispatch",
                event_type="run_queued",
            )
            dispatch_run(run.run_id)
        return serialize_run(run)

    @router.get("/runs")
    def list_runs(
        run_status: str | None = Query(default=None, alias="status", max_length=32),
        limit: int = Query(default=25, ge=1, le=100),
    ) -> list[dict]:
        """Expose a bounded reviewer queue without leaking storage object keys."""
        queue = []
        for run in repository.list_runs(status=run_status, limit=limit):
            item = serialize_run(run)
            item.pop("source_object_key")
            item.pop("formatted_object_key")
            queue.append(item)
        return queue

    @router.get("/runs/{run_id}")
    def get_run(run_id: str) -> dict:
        run = repository.get_run(run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="Run not found.")
        return serialize_run(run, include_events=True)

    @router.get("/runs/{run_id}/artifact")
    def download_formatted_document(run_id: str) -> Response:
        run = repository.get_run(run_id)
        if run is None or run.formatted_object_key is None:
            raise HTTPException(status_code=404, detail="A formatted artifact is not available for this run.")
        try:
            content = artifact_store.read(run.formatted_object_key)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail="The formatted artifact is unavailable.") from exc
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{run_id}-formatted.docx"'},
        )

    return router
