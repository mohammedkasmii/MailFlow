"""Classification worker. Run: ``python -m mailflow_app.worker``.

One job at a time: claim (leased) -> provider + V1 validation outside any transaction -> fenced, idempotent store.
"""
from __future__ import annotations

import logging
import signal
import time
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload, sessionmaker

from . import audit, jobs
from .classification import v1_adapter
from .classification.effective import refresh_effective
from .classification.mock_provider import MockProvider
from .classification.provider import ClassificationProvider, ProviderError
from .config import Settings, get_settings
from .gmail import service as gmail_service
from .db import make_engine, make_session_factory
from .models import ClassificationRun, Job, Message
from .taxonomy import Taxonomy, load_taxonomy

log = logging.getLogger("mailflow.worker")


def build_provider(settings: Settings) -> ClassificationProvider:
    if settings.classifier_provider == "mock":
        return MockProvider.from_file(settings.mock_answers_path)
    raise RuntimeError("unreachable: provider refused by configuration")


def _store_run(session: Session, job: Job, message: Message, **values) -> ClassificationRun:
    """Idempotent: at most one run per job (unique job_id)."""
    run_id = session.execute(
        insert(ClassificationRun).values(job_id=job.id, message_id=message.id, **values)
        .on_conflict_do_nothing(index_elements=["job_id"]).returning(ClassificationRun.id)
    ).scalar_one_or_none()
    if run_id is None:
        return session.execute(select(ClassificationRun).where(ClassificationRun.job_id == job.id)).scalar_one()
    return session.get(ClassificationRun, run_id)


def _load_message(session: Session, message_id: int) -> Message:
    return session.execute(select(Message).options(selectinload(Message.attachments))
                           .where(Message.id == message_id).with_for_update(of=Message)
                           .execution_options(populate_existing=True)).scalar_one()


def process_one(factory: sessionmaker[Session], provider: ClassificationProvider, taxonomy: Taxonomy,
                settings: Settings, *, gmail_reader_factory=None) -> str:
    """Claim and process one job. Returns: idle | succeeded | invalid | retry | failed | lost_lease | blocked."""
    owner = settings.worker_id
    with factory() as session:
        job = jobs.claim(session, owner=owner, lease_seconds=settings.job_lease_seconds)
        if job is None:
            return "idle"
        job_id, attempt, max_attempts, message_id = job.id, job.attempts, job.max_attempts, job.message_id
        kind, account_id = job.kind, job.account_id

    if kind == gmail_service.SYNC:
        return gmail_service.process_sync_job(factory, settings, job_id, attempt, max_attempts, account_id,
                                              reader_factory=gmail_reader_factory)
    with factory() as session:
        source = session.execute(select(Message.source).where(Message.id == message_id)).scalar_one()
    if source != "fixture":
        # Real e-mail content never reaches any AI provider before M3 is approved: fail the job, keep NOT_ANALYSED.
        with factory() as session, session.begin():
            job = jobs.lock_owned(session, job_id, owner)
            if job is None:
                return "lost_lease"
            job.status, job.finished_at, job.last_error = "FAILED", func.now(), "REAL_MESSAGE_AI_DISABLED"
            audit.record(session, actor=audit.SYSTEM_WORKER, action="AI_BLOCKED_REAL_MESSAGE", message_id=message_id,
                         details={"job_id": job_id})
        return "blocked"

    outcome, error = None, None
    if attempt > max_attempts:
        error = ProviderError("ATTEMPTS_EXHAUSTED", transient=False)  # e.g. repeated worker crashes
    else:
        with factory() as session:
            message = session.execute(select(Message).options(selectinload(Message.attachments))
                                      .where(Message.id == message_id)).scalar_one()
            try:
                outcome = v1_adapter.classify(message, provider, taxonomy, attempt=attempt)
            except ProviderError as exc:
                error = exc
            except Exception:  # noqa: BLE001 - never let one message stop the worker; log without content
                log.exception("classification failed for job %s", job_id)
                error = ProviderError("INTERNAL_ERROR", transient=True)

    with factory() as session, session.begin():
        job = jobs.lock_owned(session, job_id, owner)
        if job is None:
            return "lost_lease"  # another worker reclaimed it: never write a result
        message = _load_message(session, message_id)
        if outcome is not None:
            run = _store_run(session, job, message, status=outcome.status, provider=provider.name,
                             record_version=outcome.record_version, raw_output=outcome.raw_output,
                             record=outcome.record, hard_violations=outcome.hard, soft_findings=outcome.soft)
            message.current_run_id = run.id
            message.analysis_status = "ANALYSED" if outcome.status == "VALID" else "INVALID"
            refresh_effective(message, run)
            message.version += 1
            job.status, job.finished_at, job.last_error = "SUCCEEDED", func.now(), None
            audit.record(session, actor=audit.SYSTEM_WORKER, action="CLASSIFICATION_STORED", message_id=message.id,
                         details={"run_id": run.id, "job_id": job.id, "status": outcome.status,
                                  "priority": run.record["priority"]["level"] if run.record else None,
                                  "hard": outcome.hard, "soft": outcome.soft})
            return "succeeded" if outcome.status == "VALID" else "invalid"

        assert error is not None
        job.last_error, job.lease_owner, job.lease_expires_at, job.updated_at = error.code, None, None, func.now()
        if error.transient and attempt < max_attempts:
            delay = settings.job_backoff_base_seconds * (2 ** (attempt - 1))
            job.status, job.run_after = "QUEUED", func.now() + timedelta(seconds=min(delay, 300))
            audit.record(session, actor=audit.SYSTEM_WORKER, action="ANALYSIS_RETRY_SCHEDULED",
                         message_id=message.id, details={"job_id": job.id, "attempt": attempt, "error": error.code})
            return "retry"
        run = _store_run(session, job, message, status="FAILED", provider=provider.name, error_code=error.code)
        job.status, job.finished_at = "FAILED", func.now()
        if message.current_run_id is None:  # keep an earlier valid analysis if there is one
            message.analysis_status = "FAILED"
            refresh_effective(message, None)
            message.version += 1
        audit.record(session, actor=audit.SYSTEM_WORKER, action="ANALYSIS_FAILED", message_id=message.id,
                     details={"job_id": job.id, "run_id": run.id, "attempts": attempt, "error": error.code})
        return "failed"


def run_forever() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = get_settings()
    factory = make_session_factory(make_engine(settings.database_url))
    taxonomy = load_taxonomy(settings.taxonomy_path, settings.priority_rules_path)
    provider = build_provider(settings)
    stop = {"flag": False}

    def _stop(*_):
        stop["flag"] = True

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    log.info("worker %s started (provider=%s)", settings.worker_id, provider.name)
    while not stop["flag"]:
        try:
            gmail_service.maybe_enqueue_periodic(factory, settings)
            result = process_one(factory, provider, taxonomy, settings)
        except Exception:  # noqa: BLE001 - e.g. database restarting; back off and keep running
            log.exception("worker loop error")
            result = "idle"
        if result != "idle":
            log.info("job processed: %s", result)
        else:
            time.sleep(settings.worker_poll_seconds)
    log.info("worker stopped")


if __name__ == "__main__":
    run_forever()
