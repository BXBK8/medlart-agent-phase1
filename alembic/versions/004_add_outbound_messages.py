"""add outbound messages table

Revision ID: 004
Revises: 003
Create Date: 2026-12-26 21:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "004"
down_revision: str | None = "003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "outbound_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("channel_account_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("message_type", sa.String(length=50), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], name="fk_outbound_messages_conversation_id"),
        sa.ForeignKeyConstraint(["channel_account_id"], ["channel_accounts.id"], name="fk_outbound_messages_channel_account_id"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_outbound_messages_id"), "outbound_messages", ["id"], unique=False)
    op.create_index(op.f("ix_outbound_messages_conversation_id"), "outbound_messages", ["conversation_id"], unique=False)
    op.create_index(op.f("ix_outbound_messages_channel_account_id"), "outbound_messages", ["channel_account_id"], unique=False)
    op.create_index(op.f("ix_outbound_messages_idempotency_key"), "outbound_messages", ["idempotency_key"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_outbound_messages_idempotency_key"), table_name="outbound_messages")
    op.drop_index(op.f("ix_outbound_messages_channel_account_id"), table_name="outbound_messages")
    op.drop_index(op.f("ix_outbound_messages_conversation_id"), table_name="outbound_messages")
    op.drop_index(op.f("ix_outbound_messages_id"), table_name="outbound_messages")
    op.drop_table("outbound_messages")
