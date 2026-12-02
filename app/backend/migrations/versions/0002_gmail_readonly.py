"""M2 Gmail read-only connection: message source/recipients, Gmail account, OAuth state, sync jobs.

Revision ID: 0002_gmail_readonly
Revises: 0001_initial
Create Date: 2026-12-02
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002_gmail_readonly"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

OLD_STATUSES = "analysis_status IN ('PENDING', 'ANALYSED', 'INVALID', 'FAILED')"
NEW_STATUSES = "analysis_status IN ('PENDING', 'ANALYSED', 'INVALID', 'FAILED', 'NOT_ANALYSED')"


def upgrade() -> None:
    op.add_column("messages", sa.Column("source", sa.String(20), nullable=False, server_default="fixture"))
    op.add_column("messages", sa.Column("recipients", postgresql.JSONB(), nullable=False,
                                        server_default=sa.text("'[]'::jsonb")))
    op.add_column("messages", sa.Column("body_truncated", sa.Boolean(), nullable=False, server_default="false"))
    op.create_check_constraint("ck_messages_source", "messages", "source IN ('fixture', 'gmail')")
    op.drop_constraint("ck_messages_analysis_status", "messages", type_="check")
    op.create_check_constraint("ck_messages_analysis_status", "messages", NEW_STATUSES)

    op.create_table(
        "gmail_accounts",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("encrypted_refresh_token", sa.LargeBinary()),
        sa.Column("scopes", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("connected_by", sa.String(255)),
        sa.Column("connected_at", sa.DateTime(timezone=True)),
        sa.Column("history_id", sa.String(32)),
        sa.Column("last_sync_started_at", sa.DateTime(timezone=True)),
        sa.Column("last_success_at", sa.DateTime(timezone=True)),
        sa.Column("last_error_code", sa.String(100)),
        sa.Column("messages_imported", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('CONNECTED', 'REVOKED', 'DISCONNECTED', 'ERROR')", name="ck_gmail_accounts_status"),
    )
    op.create_table(
        "oauth_states",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("state_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("encrypted_code_verifier", sa.LargeBinary(), nullable=False),
        sa.Column("created_by", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
    )
    op.alter_column("jobs", "message_id", existing_type=sa.BigInteger(), nullable=True)
    op.add_column("jobs", sa.Column("account_id", sa.BigInteger(),
                                    sa.ForeignKey("gmail_accounts.id", ondelete="CASCADE")))


def downgrade() -> None:
    op.execute("DELETE FROM jobs WHERE message_id IS NULL")
    op.drop_column("jobs", "account_id")
    op.alter_column("jobs", "message_id", existing_type=sa.BigInteger(), nullable=False)
    op.drop_table("oauth_states")
    op.drop_table("gmail_accounts")
    op.execute("DELETE FROM messages WHERE source = 'gmail'")
    op.drop_constraint("ck_messages_analysis_status", "messages", type_="check")
    op.create_check_constraint("ck_messages_analysis_status", "messages", OLD_STATUSES)
    op.drop_constraint("ck_messages_source", "messages", type_="check")
    op.drop_column("messages", "body_truncated")
    op.drop_column("messages", "recipients")
    op.drop_column("messages", "source")
