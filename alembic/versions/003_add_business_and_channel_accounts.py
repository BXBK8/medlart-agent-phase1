"""add business and channel accounts

Revision ID: 003
Revises: 002
Create Date: 2026-12-26 20:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "003"
down_revision: str | None = "002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "business_accounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_business_accounts_id"), "business_accounts", ["id"], unique=False)

    op.create_table(
        "channel_accounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("business_account_id", sa.Integer(), nullable=False),
        sa.Column("channel_type", sa.Enum("WHATSAPP", "INSTAGRAM", name="channeltype"), nullable=False),
        sa.Column("platform_account_id", sa.String(length=255), nullable=False),
        sa.Column("phone_number", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["business_account_id"], ["business_accounts.id"], name="fk_channel_accounts_business_account_id"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_channel_accounts_id"), "channel_accounts", ["id"], unique=False)
    op.create_index(op.f("ix_channel_accounts_platform_account_id"), "channel_accounts", ["platform_account_id"], unique=True)

    op.add_column("contacts", sa.Column("channel_account_id", sa.Integer(), nullable=False))
    op.create_index(op.f("ix_contacts_channel_account_id"), "contacts", ["channel_account_id"], unique=False)
    op.create_foreign_key("fk_contacts_channel_account_id", "contacts", "channel_accounts", ["channel_account_id"], ["id"])

    op.drop_column("contacts", "channel")

    op.create_unique_constraint("uq_contact_channel_account", "contacts", ["channel_account_id", "channel_id"])

    op.add_column("conversations", sa.Column("channel_account_id", sa.Integer(), nullable=False))
    op.add_column("conversations", sa.Column("version", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_conversations_channel_account_id"), "conversations", ["channel_account_id"], unique=False)
    op.create_foreign_key("fk_conversations_channel_account_id", "conversations", "channel_accounts", ["channel_account_id"], ["id"])

    op.add_column("inbound_events", sa.Column("channel_account_id", sa.Integer(), nullable=False))
    op.create_index(op.f("ix_inbound_events_channel_account_id"), "inbound_events", ["channel_account_id"], unique=False)
    op.create_foreign_key("fk_inbound_events_channel_account_id", "inbound_events", "channel_accounts", ["channel_account_id"], ["id"])

    op.add_column("jobs", sa.Column("channel_account_id", sa.Integer(), nullable=False))
    op.create_index(op.f("ix_jobs_channel_account_id"), "jobs", ["channel_account_id"], unique=False)
    op.create_foreign_key("fk_jobs_channel_account_id", "jobs", "channel_accounts", ["channel_account_id"], ["id"])


def downgrade() -> None:
    op.drop_constraint("fk_jobs_channel_account_id", "jobs", type_="foreignkey")
    op.drop_index(op.f("ix_jobs_channel_account_id"), table_name="jobs")
    op.drop_column("jobs", "channel_account_id")

    op.drop_constraint("fk_inbound_events_channel_account_id", "inbound_events", type_="foreignkey")
    op.drop_index(op.f("ix_inbound_events_channel_account_id"), table_name="inbound_events")
    op.drop_column("inbound_events", "channel_account_id")

    op.drop_constraint("fk_conversations_channel_account_id", "conversations", type_="foreignkey")
    op.drop_index(op.f("ix_conversations_channel_account_id"), table_name="conversations")
    op.drop_column("conversations", "version")
    op.drop_column("conversations", "channel_account_id")

    op.drop_constraint("uq_contact_channel_account", "contacts", type_="unique")
    op.drop_constraint("fk_contacts_channel_account_id", "contacts", type_="foreignkey")
    op.drop_index(op.f("ix_contacts_channel_account_id"), table_name="contacts")
    op.add_column("contacts", sa.Column("channel", sa.String(length=50), nullable=False))
    op.drop_column("contacts", "channel_account_id")

    op.drop_index(op.f("ix_channel_accounts_platform_account_id"), table_name="channel_accounts")
    op.drop_index(op.f("ix_channel_accounts_id"), table_name="channel_accounts")
    op.drop_table("channel_accounts")

    op.drop_index(op.f("ix_business_accounts_id"), table_name="business_accounts")
    op.drop_table("business_accounts")
