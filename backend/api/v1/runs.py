"""Create immutable manuscript-preparation runs."""

import hashlib
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from persistence.run_repository import RunRepository


MAX_DOCX_BYTES = 10 * 1024 * 1024


def create_runs_router(repository: RunRepository) -> APIRouter:
    """Build the run API with its persistence dependency supplied by the application."""
    router = APIRouter(prefix="/v1/runs", tags=["runs"])

    @router.post("", status_code=status.HTTP_201_CREATED)
    async def create_run(
        file: UploadFile = File(...),
        journal_profile_id: str = Form(...),
        rule_set_id: str = Form(...),
        article_type: str = Form(...),
        submission_stage: str = Form(...),
    ) -> dict[str, str]:
        if not file.filename or not file.filename.lower().endswith(".docx"):
            raise HTTPException(status_code=415, detail="Only .docx files are supported in the pilot.")

        source_bytes = await file.read()
        if not source_bytes:
            raise HTTPException(status_code=422, detail="The uploaded DOCX is empty.")
        if len(source_bytes) > MAX_DOCX_BYTES:
            raise HTTPException(status_code=413, detail="The uploaded DOCX exceeds the 10 MiB pilot limit.")

        values = {
            "journal_profile_id": journal_profile_id,
            "rule_set_id": rule_set_id,
            "article_type": article_type,
            "submission_stage": submission_stage,
        }
        if any(not value.strip() for value in values.values()):
            raise HTTPException(status_code=422, detail="Submission context fields cannot be blank.")

        run_id = f"run_{uuid4().hex}"
        source_sha256 = hashlib.sha256(source_bytes).hexdigest()
        run = repository.create_run(
            run_id=run_id,
            source_sha256=source_sha256,
            **values,
        )
        return {
            "run_id": run.run_id,
            "status": run.status,
            "journal_profile_id": run.journal_profile_id,
            "rule_set_id": run.rule_set_id,
            "source_sha256": run.source_sha256,
            "article_type": run.article_type,
            "submission_stage": run.submission_stage,
        }

    return router
