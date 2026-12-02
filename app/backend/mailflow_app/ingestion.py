"""Fictional e-mail ingestion (M1). Idempotent on the external message id; one transaction per message.

Each new message is stored with its attachment metadata and gets exactly one initial classification job.
Re-ingesting the same id never duplicates anything; different content under an existing id is refused (reported).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from . import audit, jobs
from .models import Attachment, Message


@dataclass
class IngestReport:
    inserted: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    conflicting: list[str] = field(default_factory=list)


def content_hash(item: dict[str, Any]) -> str:
    keys = ("external_id", "thread_id", "received_at", "sender_name", "sender_email", "subject", "body_text",
            "quoted_history", "attachments")
    canonical = json.dumps({k: item.get(k) for k in keys}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_fixture_file(path: Path) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("fictional") is not True:
        raise ValueError("Fixture file must declare fictional=true")
    return data["messages"]


def ingest_one(session: Session, item: dict[str, Any], *, max_attempts: int, source: str = "fixture") -> str:
    """Fictional fixtures get one classification job (mock provider). Real Gmail messages are stored NOT_ANALYSED
    and never get a classification job: real content must not reach any AI provider before M3 is approved."""
    real = source == "gmail"
    digest = content_hash(item)
    message_id = session.execute(
        insert(Message).values(
            external_id=item["external_id"], thread_id=item.get("thread_id"),
            received_at=datetime.fromisoformat(item["received_at"]), sender_name=item.get("sender_name"),
            sender_email=item["sender_email"], subject=item["subject"], body_text=item["body_text"],
            quoted_history=item.get("quoted_history") or "", content_sha256=digest, source=source,
            analysis_status="NOT_ANALYSED" if real else "PENDING", recipients=item.get("recipients") or [],
            body_truncated=bool(item.get("body_truncated")))
        .on_conflict_do_nothing(index_elements=["external_id"]).returning(Message.id)
    ).scalar_one_or_none()
    if message_id is None:
        existing = session.execute(select(Message.content_sha256)
                                   .where(Message.external_id == item["external_id"])).scalar_one()
        return "unchanged" if existing == digest else "conflicting"
    for position, att in enumerate(item.get("attachments") or []):
        session.add(Attachment(message_id=message_id, position=position, filename=att["filename"],
                               mime_type=att.get("mime_type"), size_bytes=att.get("size_bytes")))
    if not real:
        jobs.enqueue(session, message_id=message_id, dedupe_key=f"classify:{item['external_id']}:initial",
                     max_attempts=max_attempts)
    audit.record(session, actor=audit.SYSTEM_INGESTION, action="INGESTED", message_id=message_id,
                 details={"source": source, "attachments": len(item.get("attachments") or []),
                          **({} if real else {"external_id": item["external_id"]})})
    return "inserted"


def ingest(factory: sessionmaker[Session], items: list[dict[str, Any]], *, max_attempts: int,
           source: str = "fixture") -> IngestReport:
    report = IngestReport()
    for item in items:
        with factory() as session, session.begin():
            outcome = ingest_one(session, item, max_attempts=max_attempts, source=source)
        getattr(report, outcome).append(item["external_id"])
    return report
