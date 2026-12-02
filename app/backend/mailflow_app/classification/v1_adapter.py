"""Application adapter around the existing, unchanged V1 contract (benchmarks/src/mailflow_benchmark/v1_contract.py).

Only the pure functions are reused (validate_v1, assemble). The benchmark authorisation, budget ledger, dataset
registry and experiment runner are deliberately NOT used by the application.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from mailflow_benchmark.v1_contract import RECORD_VERSION, assemble, validate_v1

from ..models import Message
from ..taxonomy import Taxonomy
from .provider import ClassificationProvider


@dataclass(frozen=True)
class Outcome:
    status: str                  # VALID | CONTRACT_INVALID
    raw_output: Any              # the provider's original prediction, kept for audit
    record: dict[str, Any]       # mailflow-v1-record
    hard: list[str]
    soft: list[str]
    record_version: str = RECORD_VERSION


def email_for_contract(message: Message) -> dict[str, Any]:
    return {
        "message_ref": message.external_id,
        "subject": message.subject,
        "current_body": message.body_text,
        "quoted_history": message.quoted_history or "",
        "attachments": [{"name": a.filename, "mime_type": a.mime_type} for a in message.attachments],
    }


def classify(message: Message, provider: ClassificationProvider, taxonomy: Taxonomy, *, attempt: int) -> Outcome:
    """Provider call, then the real deterministic V1 validation and record assembly.

    Deadlines are resolved against the message's received date. ``store_content=True`` keeps the summary and
    evidence quotes in the record; M1 only processes fictional fixtures (retention for real data: Q-09).
    """
    email = email_for_contract(message)
    raw = provider.classify(email, attempt=attempt)
    hard, soft = validate_v1(raw, email, taxonomy.category_ids, taxonomy.sub_parent)
    record = assemble(raw, email, hard, soft, message.received_at, store_content=True)
    status = "VALID" if record["contract"]["valid"] else "CONTRACT_INVALID"
    return Outcome(status=status, raw_output=raw, record=record, hard=list(hard), soft=list(soft))
