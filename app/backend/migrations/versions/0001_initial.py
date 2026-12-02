"""M1 initial schema: messages, attachments, jobs, classification runs, audit events.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-02
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "messages",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("external_id", sa.String(255), nullable=False, unique=True),
        sa.Column("thread_id", sa.String(255)),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sender_name", sa.String(255)),
        sa.Column("sender_email", sa.String(320), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("quoted_history", sa.Text(), nullable=False, server_default=""),
        sa.Column("content_sha256", sa.String(64), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("triage_state", sa.String(20), nullable=False, server_default="A_TRAITER"),
        sa.Column("analysis_status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("current_run_id", sa.BigInteger()),
        sa.Column("corrections", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("eff_primary_category_id", sa.String(64)),
        sa.Column("eff_category_ids", postgresql.ARRAY(sa.Text()), nullable=False,
                  server_default=sa.text("'{}'::text[]")),
        sa.Column("eff_subcategory_ids", postgresql.ARRAY(sa.Text()), nullable=False,
                  server_default=sa.text("'{}'::text[]")),
        sa.Column("eff_priority", sa.String(2)),
        sa.Column("eff_action_required", sa.Boolean()),
        sa.Column("eff_review_required", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("eff_is_reminder", sa.Boolean(), nullable=False, server_default="false"),
        sa.CheckConstraint("triage_state IN ('A_TRAITER', 'REPORTE', 'TRIE')", name="ck_messages_triage_state"),
        sa.CheckConstraint("analysis_status IN ('PENDING', 'ANALYSED', 'INVALID', 'FAILED')",
                           name="ck_messages_analysis_status"),
        sa.CheckConstraint("eff_priority IS NULL OR eff_priority IN ('P1', 'P2', 'P3', 'P4')",
                           name="ck_messages_priority"),
    )
    op.create_index("ix_messages_received_at", "messages", ["received_at"])
    op.create_index("ix_messages_triage_state", "messages", ["triage_state"])
    op.create_index("ix_messages_eff_category_ids", "messages", ["eff_category_ids"], postgresql_using="gin")
    op.create_index("ix_messages_eff_subcategory_ids", "messages", ["eff_subcategory_ids"], postgresql_using="gin")

    op.create_table(
        "attachments",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("message_id", sa.BigInteger(), sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("mime_type", sa.String(255)),
        sa.Column("size_bytes", sa.BigInteger()),
    )
    op.create_index("ix_attachments_message_id", "attachments", ["message_id"])

    op.create_table(
        "jobs",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("kind", sa.String(50), nullable=False),
        sa.Column("message_id", sa.BigInteger(), sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dedupe_key", sa.String(255), nullable=False, unique=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="QUEUED"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("run_after", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("lease_owner", sa.String(255)),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('QUEUED', 'RUNNING', 'SUCCEEDED', 'FAILED')", name="ck_jobs_status"),
    )
    op.create_index("ix_jobs_claim", "jobs", ["status", "run_after"])
    op.create_index("ix_jobs_message_id", "jobs", ["message_id"])

    op.create_table(
        "classification_runs",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("message_id", sa.BigInteger(), sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.BigInteger(), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False,
                  unique=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("record_version", sa.String(64)),
        sa.Column("raw_output", postgresql.JSONB()),
        sa.Column("record", postgresql.JSONB()),
        sa.Column("hard_violations", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("soft_findings", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("error_code", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('VALID', 'CONTRACT_INVALID', 'FAILED')", name="ck_runs_status"),
    )
    op.create_index("ix_classification_runs_message_id", "classification_runs", ["message_id"])
    op.create_foreign_key("fk_messages_current_run", "messages", "classification_runs", ["current_run_id"], ["id"])

    op.create_table(
        "audit_events",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("message_id", sa.BigInteger(), sa.ForeignKey("messages.id", ondelete="CASCADE")),
        sa.Column("actor", sa.String(255), nullable=False),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("details", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_audit_message_created", "audit_events", ["message_id", "created_at"])


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_constraint("fk_messages_current_run", "messages", type_="foreignkey")
    op.drop_table("classification_runs")
    op.drop_table("jobs")
    op.drop_table("attachments")
    op.drop_table("messages")
