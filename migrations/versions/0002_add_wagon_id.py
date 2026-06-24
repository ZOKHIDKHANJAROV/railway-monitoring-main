"""add wagon_id column, make image_path nullable

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-11 00:00:00
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Add wagon_id column (backfill with camera_id value)
    op.add_column(
        "detections",
        sa.Column("wagon_id", sa.String(length=64), nullable=True),
    )
    op.execute("UPDATE detections SET wagon_id = camera_id")
    op.alter_column("detections", "wagon_id", nullable=False)
    op.create_index("ix_detections_wagon_id", "detections", ["wagon_id"])

    # Make image_path nullable
    op.alter_column("detections", "image_path", nullable=True)


def downgrade() -> None:
    op.drop_index("ix_detections_wagon_id", table_name="detections")
    op.drop_column("detections", "wagon_id")
    op.alter_column("detections", "image_path", nullable=False)
