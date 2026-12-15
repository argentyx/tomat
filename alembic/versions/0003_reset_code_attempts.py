"""Count wrong attempts for password-reset codes.

Revision ID: 0003_reset_code_attempts
Revises: 0002_session_task_title
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_reset_code_attempts"
down_revision: str | None = "0002_session_task_title"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 6-значный код можно перебрать, поэтому считаем неверные попытки:
    # после settings.reset_code_max_attempts код перестаёт действовать.
    op.add_column(
        "password_reset_tokens",
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("password_reset_tokens", "attempts")
