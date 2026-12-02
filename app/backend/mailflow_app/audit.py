from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from .models import AuditEvent

SYSTEM_WORKER = "system:worker"
SYSTEM_INGESTION = "system:ingestion"


def record(session: Session, *, actor: str, action: str, message_id: int | None, details: dict[str, Any] | None = None):
    """Append an audit event. Details hold identifiers and field values, never e-mail content or secrets."""
    session.add(AuditEvent(actor=actor, action=action, message_id=message_id, details=details or {}))
