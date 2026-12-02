from __future__ import annotations

import copy
import threading

from sqlalchemy import func, select

from mailflow_app.ingestion import ingest
from mailflow_app.models import Attachment, AuditEvent, Job, Message


def _counts(factory):
    with factory() as s:
        return tuple(s.execute(select(func.count()).select_from(m)).scalar_one()
                     for m in (Message, Job, Attachment, AuditEvent))


def test_ingestion_is_idempotent(factory, fixtures, settings):
    first = ingest(factory, fixtures, max_attempts=settings.job_max_attempts)
    assert len(first.inserted) == 18 and not first.unchanged and not first.conflicting
    after_first = _counts(factory)
    assert after_first[:3] == (18, 18, sum(len(f["attachments"]) for f in fixtures))
    second = ingest(factory, fixtures, max_attempts=settings.job_max_attempts)
    assert not second.inserted and len(second.unchanged) == 18
    assert _counts(factory) == after_first  # no new message, job, attachment or audit event


def test_concurrent_duplicate_ingestion_creates_each_message_once(factory, fixtures, settings):
    barrier = threading.Barrier(4)
    errors = []

    def run():
        try:
            barrier.wait()
            ingest(factory, fixtures, max_attempts=settings.job_max_attempts)
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=run) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    messages, jobs_, *_ = _counts(factory)
    assert (messages, jobs_) == (18, 18)


def test_changed_content_under_an_existing_id_is_refused(factory, fixtures, settings):
    ingest(factory, fixtures[:1], max_attempts=settings.job_max_attempts)
    altered = copy.deepcopy(fixtures[0])
    altered["subject"] = "Sujet modifié"
    report = ingest(factory, [altered], max_attempts=settings.job_max_attempts)
    assert report.conflicting == [altered["external_id"]]
    with factory() as s:
        assert s.execute(select(Message.subject)).scalar_one() == fixtures[0]["subject"]
