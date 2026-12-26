"""add human control infrastructure

Revision ID: 005
Revises: 004
Create Date: 2026-12-26 22:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "005"
down_revision: str | None = "004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "system_state",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("runtime_mode", sa.String(length=50), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("updated_by", sa.String(length=100), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("id = 1", name="ck_system_state_single_row"),
    )
    op.execute("INSERT INTO system_state (id, runtime_mode) VALUES (1, 'OFF')")

    op.create_table(
        "handoffs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=100), nullable=False),
        sa.Column("triggered_at", sa.DateTime(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.Column("resolved_by", sa.String(length=100), nullable=True),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], name="fk_handoffs_conversation_id"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_handoffs_id"), "handoffs", ["id"], unique=False)

    op.create_table(
        "takeover_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("human_user_id", sa.String(length=100), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.Column("source", sa.String(length=50), nullable=True),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], name="fk_takeover_events_conversation_id"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_takeover_events_id"), "takeover_events", ["id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_takeover_events_id"), table_name="takeover_events")
    op.drop_table("takeover_events")
    op.drop_index(op.f("ix_handoffs_id"), table_name="handoffs")
    op.drop_table("handoffs")
    op.drop_table("system_state")
