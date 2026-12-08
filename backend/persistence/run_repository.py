"""Transactional repository for run status and ordered stage events."""

from sqlalchemy import func, select

from domain.run_state import RunStatus, transition as validate_transition
from persistence.models import RunRecord, StageEventRecord


class RunRepository:
    def __init__(self, session_factory):
        self._session_factory = session_factory

    def create_run(
        self,
        *,
        run_id: str,
        journal_profile_id: str,
        source_sha256: str,
        rule_set_id: str,
        article_type: str,
        submission_stage: str,
    ) -> RunRecord:
        with self._session_factory.begin() as session:
            run = RunRecord(
                run_id=run_id,
                journal_profile_id=journal_profile_id,
                source_sha256=source_sha256,
                rule_set_id=rule_set_id,
                article_type=article_type,
                submission_stage=submission_stage,
                status=RunStatus.CREATED.value,
            )
            session.add(run)
            session.add(
                StageEventRecord(
                    run_id=run_id,
                    sequence=1,
                    stage="intake",
                    event_type="run_created",
                )
            )
        return run

    def get_run(self, run_id: str) -> RunRecord | None:
        with self._session_factory() as session:
            return session.get(RunRecord, run_id)

    def transition(
        self,
        *,
        run_id: str,
        target_status: str,
        stage: str,
        event_type: str,
    ) -> RunRecord:
        with self._session_factory.begin() as session:
            run = session.get(RunRecord, run_id)
            if run is None:
                raise KeyError(f"Run '{run_id}' does not exist.")

            next_status = validate_transition(RunStatus(run.status), RunStatus(target_status))
            previous_sequence = session.scalar(
                select(func.max(StageEventRecord.sequence)).where(StageEventRecord.run_id == run_id)
            )
            run.status = next_status.value
            session.add(
                StageEventRecord(
                    run_id=run_id,
                    sequence=(previous_sequence or 0) + 1,
                    stage=stage,
                    event_type=event_type,
                )
            )
        return run

    def list_events(self, run_id: str) -> list[StageEventRecord]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(StageEventRecord)
                    .where(StageEventRecord.run_id == run_id)
                    .order_by(StageEventRecord.sequence)
                )
            )
