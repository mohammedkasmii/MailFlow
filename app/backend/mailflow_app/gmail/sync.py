"""Gmail synchronisation (read-only).

- Initial (no cursor): the profile's historyId is taken FIRST, then at most ``gmail_initial_max_messages`` message ids
  of the configured label are listed (paginated) and imported.
- Incremental: History API (``messageAdded``) from the stored cursor, at most ``gmail_sync_max_messages`` per run;
  when the cap is reached the cursor stops at the last fully processed history record.
- Cursor expired (HTTP 404): bounded recovery = re-list recent messages (idempotent) and restart from the profile.
- Ingestion is idempotent on the Gmail message id; already-imported ids are not even fetched again.
The new cursor is returned; the caller stores it in the same fenced transaction that completes the job.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from ..config import Settings
from ..ingestion import ingest_one
from ..models import Message
from . import mime
from .client import GmailApiError, GmailReader, HistoryExpired


class MailboxMismatch(GmailApiError):
    def __init__(self):
        super().__init__("MAILBOX_MISMATCH", transient=False)


@dataclass
class SyncOutcome:
    mode: str                 # initial | incremental | recovery
    history_id: str
    imported: int = 0
    already_present: int = 0
    listed: int = 0


def _known(factory: sessionmaker[Session], ids: list[str]) -> set[str]:
    if not ids:
        return set()
    with factory() as session:
        return set(session.execute(select(Message.external_id).where(Message.external_id.in_(ids))).scalars())


def _list_recent(reader: GmailReader, settings: Settings, cap: int) -> list[str]:
    ids: list[str] = []
    page_token = None
    while len(ids) < cap:
        page = reader.list_message_ids(label=settings.gmail_label, page_token=page_token,
                                       max_results=min(settings.gmail_page_size, cap - len(ids)))
        ids += [m["id"] for m in page.get("messages") or []]
        page_token = page.get("nextPageToken")
        if not page_token:
            break
    return ids[:cap]


def _history_ids(reader: GmailReader, settings: Settings, cursor: str) -> tuple[list[str], str]:
    ids: list[str] = []
    seen: set[str] = set()
    page_token, new_cursor = None, cursor
    cap = settings.gmail_sync_max_messages
    while True:
        page = reader.list_history(start_history_id=cursor, label=settings.gmail_label, page_token=page_token,
                                   max_results=settings.gmail_page_size)
        for record in page.get("history") or []:
            added = [m["message"]["id"] for m in record.get("messagesAdded") or [] if m.get("message", {}).get("id")]
            fresh = list(dict.fromkeys(i for i in added if i not in seen))  # dedupe within the record too
            if len(ids) + len(fresh) > cap:
                return ids, new_cursor  # cap reached: resume after the last complete record next time
            ids += fresh
            seen.update(fresh)
            new_cursor = str(record.get("id") or new_cursor)
        page_token = page.get("nextPageToken")
        if not page_token:
            return ids, str(page.get("historyId") or new_cursor)


def run_sync(factory: sessionmaker[Session], settings: Settings, reader: GmailReader, cursor: str | None,
             *, on_progress: Callable[[int], None] | None = None) -> SyncOutcome:
    profile = reader.profile()
    expected = (settings.gmail_expected_mailbox or "").strip().lower()
    if (profile.get("emailAddress") or "").strip().lower() != expected:
        raise MailboxMismatch()
    if cursor is None:
        outcome = SyncOutcome("initial", str(profile["historyId"]))
        ids = _list_recent(reader, settings, settings.gmail_initial_max_messages)
    else:
        try:
            ids, new_cursor = _history_ids(reader, settings, cursor)
            outcome = SyncOutcome("incremental", new_cursor)
        except HistoryExpired:
            outcome = SyncOutcome("recovery", str(profile["historyId"]))
            ids = _list_recent(reader, settings, settings.gmail_sync_max_messages)
    outcome.listed = len(ids)
    known = _known(factory, ids)
    for message_id in reversed(ids):  # oldest first
        if message_id in known:
            outcome.already_present += 1
            continue
        item = mime.parse_message(reader.get_message(message_id))
        with factory() as session, session.begin():
            result = ingest_one(session, item, max_attempts=settings.job_max_attempts, source="gmail")
        outcome.imported += result == "inserted"
        outcome.already_present += result != "inserted"
        if on_progress:
            on_progress(outcome.imported)
    return outcome
