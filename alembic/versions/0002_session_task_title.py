"""Snapshot task title on focus sessions.

Revision ID: 0002_session_task_title
Revises: 0001_initial
Create Date: 2026-11-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_session_task_title"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "focus_sessions",
        sa.Column("task_title_snapshot", sa.String(length=255), nullable=True),
    )
    op.execute(
        """
        UPDATE focus_sessions AS s
        SET task_title_snapshot = t.title
        FROM tasks AS t
        WHERE s.task_id = t.id AND s.task_title_snapshot IS NULL
        """
    )


def downgrade() -> None:
    op.drop_column("focus_sessions", "task_title_snapshot")
