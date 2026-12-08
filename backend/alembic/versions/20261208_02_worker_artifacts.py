"""Add persisted worker output and verification evidence.

Revision ID: 20261208_02
Revises: 20261208_01
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_02"
down_revision = "20261208_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("runs", sa.Column("formatted_object_key", sa.String(length=512), nullable=True))
    op.add_column("runs", sa.Column("verification_report", sa.JSON(), nullable=True))
    op.add_column("runs", sa.Column("compliance_score", sa.Integer(), nullable=True))
    op.add_column("runs", sa.Column("verification_coverage", sa.Integer(), nullable=True))


def downgrade() -> None:
    raise RuntimeError("Platform-core migration downgrades are intentionally unsupported.")
