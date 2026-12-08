"""Transactional repository for run status and ordered stage events."""

from sqlalchemy import func, select

from domain.run_fingerprint import canonical_json_sha256
from domain.run_state import RunStatus, transition as validate_transition
from persistence.models import RuleProfileRecord, RunRecord, StageEventRecord


class RunRepository:
    def __init__(self, session_factory):
        self._session_factory = session_factory

    def create_run(
        self,
        *,
        run_id: str,
        journal_profile_id: str,
        source_sha256: str,
        source_object_key: str,
        source_byte_size: int,
        rule_set_id: str,
        rule_snapshot_sha256: str,
        article_type: str,
        submission_stage: str,
    ) -> RunRecord:
        with self._session_factory.begin() as session:
            run = RunRecord(
                run_id=run_id,
                journal_profile_id=journal_profile_id,
                source_sha256=source_sha256,
                source_object_key=source_object_key,
                source_byte_size=source_byte_size,
                rule_set_id=rule_set_id,
                rule_snapshot_sha256=rule_snapshot_sha256,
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

    def create_rule_profile(
        self,
        *,
        rule_set_id: str,
        profile_key: str,
        display_name: str,
        rules: dict,
        source_url: str | None,
    ) -> RuleProfileRecord:
        rules_sha256 = canonical_json_sha256(rules)
        with self._session_factory.begin() as session:
            existing = session.get(RuleProfileRecord, rule_set_id)
            if existing is not None:
                if existing.rules_sha256 != rules_sha256:
                    raise ValueError(f"Rule profile '{rule_set_id}' already exists with different content.")
                return existing
            profile = RuleProfileRecord(
                rule_set_id=rule_set_id,
                profile_key=profile_key,
                display_name=display_name,
                rules=rules,
                rules_sha256=rules_sha256,
                source_url=source_url,
                status="approved",
            )
            session.add(profile)
        return profile

    def get_approved_rule_profile(self, rule_set_id: str) -> RuleProfileRecord | None:
        with self._session_factory() as session:
            profile = session.get(RuleProfileRecord, rule_set_id)
            if profile is None or profile.status != "approved":
                return None
            return profile

    def list_approved_rule_profiles(self) -> list[RuleProfileRecord]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(RuleProfileRecord)
                    .where(RuleProfileRecord.status == "approved")
                    .order_by(RuleProfileRecord.display_name)
                )
            )

    def get_run(self, run_id: str) -> RunRecord | None:
        with self._session_factory() as session:
            return session.get(RunRecord, run_id)

    def list_runs(self, *, status: str | None = None, limit: int = 25) -> list[RunRecord]:
        """Return a bounded, newest-first run queue for reviewer operations."""
        with self._session_factory() as session:
            statement = select(RunRecord).order_by(
                RunRecord.created_at.desc(), RunRecord.run_id.desc()
            ).limit(limit)
            if status is not None:
                statement = statement.where(RunRecord.status == status)
            return list(session.scalars(statement))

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

    def complete_verification(
        self,
        *,
        run_id: str,
        formatted_object_key: str,
        verification_report: dict,
        compliance_score: int,
        verification_coverage: int,
    ) -> RunRecord:
        """Record output evidence and atomically advance a running run to verified."""
        with self._session_factory.begin() as session:
            run = session.get(RunRecord, run_id)
            if run is None:
                raise KeyError(f"Run '{run_id}' does not exist.")
            next_status = validate_transition(RunStatus(run.status), RunStatus.VERIFIED)
            run.formatted_object_key = formatted_object_key
            run.verification_report = verification_report
            run.compliance_score = compliance_score
            run.verification_coverage = verification_coverage
            run.status = next_status.value
            previous_sequence = session.scalar(
                select(func.max(StageEventRecord.sequence)).where(StageEventRecord.run_id == run_id)
            )
            session.add(
                StageEventRecord(
                    run_id=run_id,
                    sequence=(previous_sequence or 0) + 1,
                    stage="verification",
                    event_type="artifact_verified",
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
