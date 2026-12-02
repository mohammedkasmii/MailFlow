"""PostgreSQL-backed durable jobs: idempotent enqueue, leased claim (SKIP LOCKED), fenced completion, bounded retry.

A worker that dies keeps its lease until ``lease_expires_at``; any worker may then reclaim the job. Completion is
fenced on (lease_owner, status=RUNNING), so a worker whose lease was taken over cannot write a result.
"""
from __future__ import annotations

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .models import Job

CLASSIFY = "classify"

_CLAIM = text("""
WITH candidate AS (
    SELECT id FROM jobs
    WHERE (status = 'QUEUED' AND run_after <= now())
       OR (status = 'RUNNING' AND lease_expires_at < now())
    ORDER BY run_after, id
    FOR UPDATE SKIP LOCKED
    LIMIT 1
)
UPDATE jobs AS j
SET status = 'RUNNING', lease_owner = :owner, attempts = j.attempts + 1,
    lease_expires_at = now() + make_interval(secs => :lease), updated_at = now()
FROM candidate
WHERE j.id = candidate.id
RETURNING j.id
""")


def enqueue(session: Session, *, message_id: int | None, dedupe_key: str, max_attempts: int, kind: str = CLASSIFY,
            account_id: int | None = None) -> int | None:
    """Insert a job unless one with the same dedupe key exists. Returns the new job id, or None if it existed."""
    stmt = (insert(Job).values(kind=kind, message_id=message_id, account_id=account_id, dedupe_key=dedupe_key,
                               max_attempts=max_attempts)
            .on_conflict_do_nothing(index_elements=["dedupe_key"]).returning(Job.id))
    return session.execute(stmt).scalar_one_or_none()


def claim(session: Session, *, owner: str, lease_seconds: int) -> Job | None:
    """Claim one due job (or one whose lease expired) in its own transaction."""
    with session.begin():
        job_id = session.execute(_CLAIM, {"owner": owner, "lease": lease_seconds}).scalar_one_or_none()
    if job_id is None:
        return None
    return session.get(Job, job_id, populate_existing=True)


def lock_owned(session: Session, job_id: int, owner: str) -> Job | None:
    """Inside a transaction: the job row, locked, only if this worker still holds its lease."""
    return session.execute(
        select(Job).where(Job.id == job_id, Job.lease_owner == owner, Job.status == "RUNNING")
        .with_for_update().execution_options(populate_existing=True)
    ).scalar_one_or_none()
