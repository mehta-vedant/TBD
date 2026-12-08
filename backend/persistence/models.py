"""SQLAlchemy models for durable manuscript-preparation runs."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base metadata for application-owned persistent records."""


class RuleProfileRecord(Base):
    """Approved, versioned rule snapshot that can safely govern a run."""

    __tablename__ = "rule_profiles"

    rule_set_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    profile_key: Mapped[str] = mapped_column(String(128), nullable=False)
    display_name: Mapped[str] = mapped_column(String(256), nullable=False)
    rules: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    rules_sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="approved")
    approved_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class RunRecord(Base):
    __tablename__ = "runs"

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    journal_profile_id: Mapped[str] = mapped_column(String(128), nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(128), nullable=False)
    # Nullable solely for local runs created before durable artifact storage
    # existed. New intake always supplies both fields.
    source_object_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    source_byte_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rule_set_id: Mapped[str] = mapped_column(String(128), nullable=False)
    rule_snapshot_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    formatted_object_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    verification_report: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    compliance_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    verification_coverage: Mapped[int | None] = mapped_column(Integer, nullable=True)
    article_type: Mapped[str] = mapped_column(String(64), nullable=False)
    submission_stage: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="created")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )


class StageEventRecord(Base):
    __tablename__ = "stage_events"
    __table_args__ = (UniqueConstraint("run_id", "sequence", name="uq_stage_event_sequence"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("runs.run_id", ondelete="CASCADE"), nullable=False
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    stage: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
