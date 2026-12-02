"""Persistence model. A message is stored before, and independently of, any classification: it is always listed.

- ``classification_runs`` is append-only: one row per job (unique ``job_id``), so original predictions are kept.
- ``messages.corrections`` holds the active human overrides; they win over every automatic run.
- ``messages.eff_*`` are the effective values (auto + corrections) used by inbox views and counters.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Identity, Index, Integer, LargeBinary,
                        String, Text, func, text)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

TRIAGE_STATES = ("A_TRAITER", "REPORTE", "TRIE")
ANALYSIS_STATUSES = ("PENDING", "ANALYSED", "INVALID", "FAILED", "NOT_ANALYSED")  # NOT_ANALYSED: real Gmail (M2)
MESSAGE_SOURCES = ("fixture", "gmail")
GMAIL_ACCOUNT_STATUSES = ("CONNECTED", "REVOKED", "DISCONNECTED", "ERROR")
RUN_STATUSES = ("VALID", "CONTRACT_INVALID", "FAILED")
JOB_STATUSES = ("QUEUED", "RUNNING", "SUCCEEDED", "FAILED")


class Base(DeclarativeBase):
    pass


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(_in("triage_state", TRIAGE_STATES), name="ck_messages_triage_state"),
        CheckConstraint(_in("analysis_status", ANALYSIS_STATUSES), name="ck_messages_analysis_status"),
        CheckConstraint(_in("source", MESSAGE_SOURCES), name="ck_messages_source"),
        CheckConstraint("eff_priority IS NULL OR eff_priority IN ('P1', 'P2', 'P3', 'P4')", name="ck_messages_priority"),
        Index("ix_messages_received_at", "received_at"),
        Index("ix_messages_triage_state", "triage_state"),
        Index("ix_messages_eff_category_ids", "eff_category_ids", postgresql_using="gin"),
        Index("ix_messages_eff_subcategory_ids", "eff_subcategory_ids", postgresql_using="gin"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    external_id: Mapped[str] = mapped_column(String(255), unique=True)
    thread_id: Mapped[str | None] = mapped_column(String(255))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sender_name: Mapped[str | None] = mapped_column(String(255))
    sender_email: Mapped[str] = mapped_column(String(320))
    subject: Mapped[str] = mapped_column(Text)
    body_text: Mapped[str] = mapped_column(Text)
    quoted_history: Mapped[str] = mapped_column(Text, server_default="")
    content_sha256: Mapped[str] = mapped_column(String(64))
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    version: Mapped[int] = mapped_column(Integer, server_default="1")
    triage_state: Mapped[str] = mapped_column(String(20), server_default="A_TRAITER")
    analysis_status: Mapped[str] = mapped_column(String(20), server_default="PENDING")
    current_run_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("classification_runs.id", use_alter=True, name="fk_messages_current_run"))
    corrections: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    eff_primary_category_id: Mapped[str | None] = mapped_column(String(64))
    eff_category_ids: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'::text[]"))
    eff_subcategory_ids: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'::text[]"))
    eff_priority: Mapped[str | None] = mapped_column(String(2))
    eff_action_required: Mapped[bool | None] = mapped_column(Boolean)
    eff_review_required: Mapped[bool] = mapped_column(Boolean, server_default="false")
    eff_is_reminder: Mapped[bool] = mapped_column(Boolean, server_default="false")
    source: Mapped[str] = mapped_column(String(20), server_default="fixture")
    recipients: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    body_truncated: Mapped[bool] = mapped_column(Boolean, server_default="false")

    attachments: Mapped[list[Attachment]] = relationship(
        back_populates="message", order_by="Attachment.position", cascade="all, delete-orphan")
    current_run: Mapped[ClassificationRun | None] = relationship(foreign_keys=[current_run_id], post_update=True)


class Attachment(Base):
    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    message_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("messages.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    filename: Mapped[str] = mapped_column(String(500))
    mime_type: Mapped[str | None] = mapped_column(String(255))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)

    message: Mapped[Message] = relationship(back_populates="attachments")


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint(_in("status", JOB_STATUSES), name="ck_jobs_status"),
        Index("ix_jobs_claim", "status", "run_after"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    kind: Mapped[str] = mapped_column(String(50))
    message_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("messages.id", ondelete="CASCADE"), index=True)
    account_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("gmail_accounts.id", ondelete="CASCADE"))
    dedupe_key: Mapped[str] = mapped_column(String(255), unique=True)
    status: Mapped[str] = mapped_column(String(20), server_default="QUEUED")
    attempts: Mapped[int] = mapped_column(Integer, server_default="0")
    max_attempts: Mapped[int] = mapped_column(Integer)
    run_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    lease_owner: Mapped[str | None] = mapped_column(String(255))
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ClassificationRun(Base):
    __tablename__ = "classification_runs"
    __table_args__ = (CheckConstraint(_in("status", RUN_STATUSES), name="ck_runs_status"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    message_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("messages.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    status: Mapped[str] = mapped_column(String(20))
    provider: Mapped[str] = mapped_column(String(50))
    record_version: Mapped[str | None] = mapped_column(String(64))
    raw_output: Mapped[Any | None] = mapped_column(JSONB)
    record: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    hard_violations: Mapped[list[str]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    soft_findings: Mapped[list[str]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    error_code: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_message_created", "message_id", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    message_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("messages.id", ondelete="CASCADE"))
    actor: Mapped[str] = mapped_column(String(255))
    action: Mapped[str] = mapped_column(String(50))
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GmailAccount(Base):
    """The single read-only Gmail connection. The refresh token is stored encrypted (key outside the database)."""
    __tablename__ = "gmail_accounts"
    __table_args__ = (CheckConstraint(_in("status", GMAIL_ACCOUNT_STATUSES), name="ck_gmail_accounts_status"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    encrypted_refresh_token: Mapped[bytes | None] = mapped_column(LargeBinary)
    scopes: Mapped[list[str]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    status: Mapped[str] = mapped_column(String(20))
    connected_by: Mapped[str | None] = mapped_column(String(255))
    connected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    history_id: Mapped[str | None] = mapped_column(String(32))
    last_sync_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error_code: Mapped[str | None] = mapped_column(String(100))
    messages_imported: Mapped[int] = mapped_column(Integer, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OAuthState(Base):
    """Single-use OAuth state: only its SHA-256 is stored; the PKCE verifier is encrypted."""
    __tablename__ = "oauth_states"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    state_hash: Mapped[str] = mapped_column(String(64), unique=True)
    encrypted_code_verifier: Mapped[bytes] = mapped_column(LargeBinary)
    created_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
