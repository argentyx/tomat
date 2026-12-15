"""Allow repeated reset codes (non-unique token hash).

Код сброса ищется по user_id, а не по хешу. Уникальный индекс мешал
повторной выдаче одного и того же кода в демо-режиме (RESET_CODE_STATIC).

Revision ID: 0004_reset_token_hash
Revises: 0003_reset_code_attempts
Create Date: 2026-12-01
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004_reset_token_hash"
down_revision: str | None = "0003_reset_code_attempts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index("ix_reset_tokens_hash", table_name="password_reset_tokens")


def downgrade() -> None:
    op.create_index(
        "ix_reset_tokens_hash",
        "password_reset_tokens",
        ["token_hash"],
        unique=True,
    )
