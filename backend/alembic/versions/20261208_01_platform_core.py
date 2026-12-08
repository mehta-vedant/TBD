"""Create the durable platform-core schema.

Revision ID: 20261208_01
Revises:
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "rule_profiles" not in existing_tables:
        op.create_table(
            "rule_profiles",
            sa.Column("rule_set_id", sa.String(length=128), primary_key=True),
            sa.Column("profile_key", sa.String(length=128), nullable=False),
            sa.Column("display_name", sa.String(length=256), nullable=False),
            sa.Column("rules", sa.JSON(), nullable=False),
            sa.Column("rules_sha256", sa.String(length=64), nullable=False, unique=True),
            sa.Column("source_url", sa.String(length=2048), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("approved_at", sa.DateTime(), nullable=False),
        )

    if "runs" not in existing_tables:
        op.create_table(
            "runs",
            sa.Column("run_id", sa.String(length=64), primary_key=True),
            sa.Column("journal_profile_id", sa.String(length=128), nullable=False),
            sa.Column("source_sha256", sa.String(length=128), nullable=False),
            sa.Column("source_object_key", sa.String(length=512), nullable=True),
            sa.Column("source_byte_size", sa.Integer(), nullable=True),
            sa.Column("rule_set_id", sa.String(length=128), nullable=False),
            sa.Column("rule_snapshot_sha256", sa.String(length=64), nullable=True),
            sa.Column("article_type", sa.String(length=64), nullable=False),
            sa.Column("submission_stage", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
    else:
        existing_columns = {column["name"] for column in inspector.get_columns("runs")}
        if "source_object_key" not in existing_columns:
            op.add_column("runs", sa.Column("source_object_key", sa.String(length=512), nullable=True))
        if "source_byte_size" not in existing_columns:
            op.add_column("runs", sa.Column("source_byte_size", sa.Integer(), nullable=True))
        if "rule_snapshot_sha256" not in existing_columns:
            op.add_column("runs", sa.Column("rule_snapshot_sha256", sa.String(length=64), nullable=True))

    if "stage_events" not in existing_tables:
        op.create_table(
            "stage_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("run_id", sa.String(length=64), sa.ForeignKey("runs.run_id", ondelete="CASCADE"), nullable=False),
            sa.Column("sequence", sa.Integer(), nullable=False),
            sa.Column("stage", sa.String(length=64), nullable=False),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("run_id", "sequence", name="uq_stage_event_sequence"),
        )


def downgrade() -> None:
    # This first release can upgrade an earlier local demo schema in place.
    # A destructive downgrade would risk deleting user-created runs.
    raise RuntimeError("Platform-core migration downgrades are intentionally unsupported.")
