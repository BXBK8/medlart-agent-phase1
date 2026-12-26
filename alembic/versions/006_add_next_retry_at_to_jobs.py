"""add next_retry_at to jobs for exponential backoff

Revision ID: 006
Revises: 005
Create Date: 2026-12-26 23:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "006"
down_revision: str | None = "005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("jobs", sa.Column("next_retry_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("jobs", "next_retry_at")
