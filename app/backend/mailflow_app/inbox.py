"""Inbox queries and operator actions. Every message is always listed under "Tous les e-mails", whatever its
analysis state; failed and invalid analyses are additionally listed under "À vérifier"."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from sqlalchemy import Select, and_, case, false, func, or_, select
from sqlalchemy.orm import Session, selectinload

from . import audit, jobs
from .classification.effective import (CORRECTABLE_FIELDS, CorrectionError, automatic_values, effective_values,
                                       refresh_effective, validate_correction)
from .models import TRIAGE_STATES, AuditEvent, ClassificationRun, Job, Message
from .taxonomy import REVIEW_REASON_LABELS, TRIAGE_LABELS, Taxonomy


class StaleVersion(Exception):
    """The message changed since the operator loaded it (HTTP 409)."""


class NotFound(Exception):
    pass


@dataclass(frozen=True)
class View:
    id: str
    label: str
    condition: Any


def views(taxonomy: Taxonomy) -> list[View]:
    focus = taxonomy.focus

    def focus_condition(view_id: str, fallback_sub: str | None, fallback_cat: str | None):
        spec = focus.get(view_id, {})
        subs = spec.get("subcategory_ids") or ([fallback_sub] if fallback_sub else [])
        cats = spec.get("category_ids") or ([fallback_cat] if fallback_cat else [])
        if subs:  # the business view is defined by its subcategory
            return Message.eff_subcategory_ids.overlap(subs)
        return Message.eff_category_ids.overlap(cats) if cats else false()

    return [
        View("a_traiter", "À traiter", Message.triage_state == "A_TRAITER"),
        View("urgents", "Urgents", Message.eff_priority == "P1"),
        View("devis", focus.get("FOCUS_DEVIS", {}).get("label_fr", "Devis"),
             focus_condition("FOCUS_DEVIS", None, "CAT_DEVIS")),
        View("arrets_valeur", focus.get("FOCUS_ARRET_VALEUR", {}).get("label_fr", "Arrêts de valeur"),
             focus_condition("FOCUS_ARRET_VALEUR", "SUB_ARRET_VALEURS", None)),
        View("accords_irrevocables", focus.get("FOCUS_ACCORD_IRREVOCABLE", {}).get("label_fr", "Accords irrévocables"),
             focus_condition("FOCUS_ACCORD_IRREVOCABLE", "SUB_LETTRE_IRREVOCABLE_EPAVE", None)),
        View("relances", "Relances",
             or_(Message.eff_is_reminder.is_(True), Message.eff_category_ids.any("CAT_RELANCE_SUIVI"))),
        View("a_verifier", "À vérifier",
             or_(Message.eff_review_required.is_(True), Message.analysis_status.in_(("FAILED", "INVALID")))),
        View("tous", "Tous les e-mails", Message.id.is_not(None)),
    ]


def view_by_id(taxonomy: Taxonomy, view_id: str) -> View:
    for view in views(taxonomy):
        if view.id == view_id:
            return view
    raise NotFound(view_id)


def counters(session: Session, taxonomy: Taxonomy) -> list[dict[str, Any]]:
    """Per view: messages still "À traiter" and total. A multi-category message counts once in each matching view
    and once in "Tous les e-mails"."""
    vs = views(taxonomy)
    columns = []
    for v in vs:
        columns.append(func.count().filter(and_(v.condition, Message.triage_state == "A_TRAITER")).label(f"{v.id}__todo"))
        columns.append(func.count().filter(v.condition).label(f"{v.id}__total"))
    row = session.execute(select(*columns).select_from(Message)).one()._mapping
    return [{"id": v.id, "label": v.label, "a_traiter": row[f"{v.id}__todo"], "total": row[f"{v.id}__total"]}
            for v in vs]


_PRIORITY_ORDER = case({"P1": 1, "P2": 2, "P3": 4, "P4": 5}, value=Message.eff_priority, else_=3)  # unknown < P2


def list_messages(session: Session, taxonomy: Taxonomy, *, view_id: str = "tous", q: str | None = None,
                  state: str | None = None, limit: int = 200, offset: int = 0) -> list[Message]:
    stmt: Select = select(Message).options(selectinload(Message.attachments), selectinload(Message.current_run))
    stmt = stmt.where(view_by_id(taxonomy, view_id).condition)
    if state:
        if state not in TRIAGE_STATES:
            raise NotFound(state)
        stmt = stmt.where(Message.triage_state == state)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Message.subject.ilike(pattern), Message.sender_email.ilike(pattern),
                              Message.sender_name.ilike(pattern), Message.body_text.ilike(pattern)))
    stmt = stmt.order_by(_PRIORITY_ORDER, Message.received_at.desc(), Message.id.desc()).limit(limit).offset(offset)
    return list(session.execute(stmt).scalars())


def get_message(session: Session, message_id: int, *, lock: bool = False) -> Message:
    stmt = select(Message).options(selectinload(Message.attachments), selectinload(Message.current_run)) \
        .where(Message.id == message_id)
    if lock:
        stmt = stmt.with_for_update(of=Message)
    message = session.execute(stmt.execution_options(populate_existing=True)).scalar_one_or_none()
    if message is None:
        raise NotFound(str(message_id))
    return message


def gmail_url(message: Message, mailbox: str | None) -> str | None:
    """Link that opens the original message in Gmail (read-only navigation; MailFlow never changes Gmail)."""
    if message.source != "gmail":
        return None
    return f"https://mail.google.com/mail/?authuser={quote(mailbox or '')}#all/{quote(message.external_id)}"


def summary_of(message: Message, mailbox: str | None = None) -> dict[str, Any]:
    run = message.current_run
    record = (run.record or {}) if run else {}
    return {
        "id": message.id, "external_id": message.external_id, "received_at": message.received_at.isoformat(),
        "sender_name": message.sender_name, "sender_email": message.sender_email, "subject": message.subject,
        "snippet": " ".join(message.body_text.split())[:160], "summary_fr": record.get("summary_fr"),
        "triage_state": message.triage_state, "analysis_status": message.analysis_status, "version": message.version,
        "priority": message.eff_priority, "primary_category_id": message.eff_primary_category_id,
        "category_ids": message.eff_category_ids, "subcategory_ids": message.eff_subcategory_ids,
        "action_required": message.eff_action_required, "review_required": message.eff_review_required,
        "is_reminder": message.eff_is_reminder, "attachment_count": len(message.attachments),
        "corrected": bool(message.corrections), "source": message.source, "gmail_url": gmail_url(message, mailbox),
    }


def detail_of(session: Session, message: Message, taxonomy: Taxonomy, mailbox: str | None = None) -> dict[str, Any]:
    run = message.current_run
    record = (run.record or {}) if run else {}
    eff = effective_values(message, run)
    auto = automatic_values(message.analysis_status, run)
    runs = session.execute(select(ClassificationRun).where(ClassificationRun.message_id == message.id)
                           .order_by(ClassificationRun.id)).scalars().all()
    events = session.execute(select(AuditEvent).where(AuditEvent.message_id == message.id)
                             .order_by(AuditEvent.id.desc()).limit(50)).scalars().all()
    pending = session.execute(select(func.count()).select_from(Job).where(
        Job.message_id == message.id, Job.status.in_(("QUEUED", "RUNNING")))).scalar_one()
    return {
        **summary_of(message, mailbox),
        "recipients": message.recipients or [], "body_truncated": message.body_truncated,
        "body_text": message.body_text, "quoted_history": message.quoted_history, "thread_id": message.thread_id,
        "attachments": [{"filename": a.filename, "mime_type": a.mime_type, "size_bytes": a.size_bytes,
                         "document_type_candidate": item.get("document_type_candidate")}
                        for a, item in zip(message.attachments,
                                           (record.get("attachments") or {}).get("items") or
                                           [{}] * len(message.attachments))],
        "analysis": {
            "status": message.analysis_status, "pending_jobs": pending,
            "run_id": run.id if run else None, "run_status": run.status if run else None,
            "provider": run.provider if run else None, "created_at": run.created_at.isoformat() if run else None,
            "hard_violations": run.hard_violations if run else [], "soft_findings": run.soft_findings if run else [],
            "error_code": next((r.error_code for r in reversed(runs) if r.status == "FAILED"), None),
            "record_version": run.record_version if run else None,
        },
        "evidence": record.get("evidence") or [],
        "facts": record.get("facts") or {},
        "priority_detail": record.get("priority"),
        "requested_actions": (record.get("classification") or {}).get("requested_actions") or [],
        "document_analysis": record.get("document_analysis"),
        "review": {"required": bool(eff["review_required"]),
                   "reasons": [{"code": r, "label": REVIEW_REASON_LABELS.get(r, r)} for r in eff["review_reasons"]]},
        "automatic": {k: auto[k] for k in CORRECTABLE_FIELDS},
        "original_prediction": run.raw_output if run else None,
        "corrections": message.corrections or {},
        "runs": [{"id": r.id, "status": r.status, "created_at": r.created_at.isoformat(), "error_code": r.error_code,
                  "priority": ((r.record or {}).get("priority") or {}).get("level")} for r in runs],
        "history": [{"id": e.id, "actor": e.actor, "action": e.action, "details": e.details,
                     "created_at": e.created_at.isoformat()} for e in events],
    }


def _bump(message: Message, expected_version: int) -> None:
    if message.version != expected_version:
        raise StaleVersion()
    message.version = expected_version + 1


def correct(session: Session, taxonomy: Taxonomy, message_id: int, *, expected_version: int, actor: str,
            set_fields: dict[str, Any], revert_fields: list[str]) -> Message:
    message = get_message(session, message_id, lock=True)
    _bump(message, expected_version)
    run = message.current_run
    before = effective_values(message, run)
    corrections = dict(message.corrections or {})
    unknown = (set(set_fields) | set(revert_fields)) - set(CORRECTABLE_FIELDS)
    if unknown:
        raise CorrectionError("Ce champ ne peut pas être corrigé : " + ", ".join(sorted(unknown)) + ".")
    for key in revert_fields:
        corrections.pop(key, None)
    corrections.update(set_fields)
    message.corrections = corrections
    after = effective_values(message, run)
    validate_correction(set_fields, after, taxonomy)
    refresh_effective(message, run)
    changed = {k: {"avant": before[k], "apres": after[k]} for k in CORRECTABLE_FIELDS if before[k] != after[k]}
    audit.record(session, actor=actor, action="CORRECTION", message_id=message.id,
                 details={"set": sorted(set_fields), "reverted": sorted(revert_fields), "changes": changed})
    return message


def set_triage(session: Session, message_id: int, *, expected_version: int, actor: str, state: str) -> Message:
    if state not in TRIAGE_STATES:
        raise CorrectionError("État de tri invalide : choisissez À traiter, Reporté ou Trié.")
    message = get_message(session, message_id, lock=True)
    _bump(message, expected_version)
    previous = message.triage_state
    message.triage_state = state
    audit.record(session, actor=actor, action="TRIAGE", message_id=message.id,
                 details={"avant": previous, "apres": state, "libelle": TRIAGE_LABELS[state]})
    return message


def request_reanalysis(session: Session, message_id: int, *, actor: str, max_attempts: int) -> int | None:
    """Queue a new classification job (a new run; earlier runs and human corrections are kept)."""
    message = get_message(session, message_id, lock=True)
    if message.source != "fixture":
        raise CorrectionError("L'analyse automatique des e-mails réels n'est pas activée (prévue en M3, après validation).")
    active = session.execute(select(Job.id).where(Job.message_id == message.id,
                                                  Job.status.in_(("QUEUED", "RUNNING")))).scalar_one_or_none()
    if active is not None:
        return active
    count = session.execute(select(func.count()).select_from(Job).where(Job.message_id == message.id)).scalar_one()
    job_id = jobs.enqueue(session, message_id=message.id, dedupe_key=f"classify:{message.external_id}:{count + 1}",
                          max_attempts=max_attempts)
    audit.record(session, actor=actor, action="REANALYSIS_REQUESTED", message_id=message.id, details={"job_id": job_id})
    return job_id


__all__ = ["StaleVersion", "NotFound", "CorrectionError", "views", "counters", "list_messages", "get_message",
           "summary_of", "detail_of", "correct", "set_triage", "request_reanalysis"]
