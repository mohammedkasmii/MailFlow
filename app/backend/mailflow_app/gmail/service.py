"""Gmail connection state, sync scheduling and the worker step for ``gmail_sync`` jobs."""
from __future__ import annotations

from datetime import timedelta
from typing import Any, Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from .. import audit, jobs
from ..config import Settings
from ..models import GmailAccount, Job
from . import oauth
from .client import CredentialsRevoked, GmailApiError, GmailReader
from .crypto import TokenCipher, TokenCipherError
from .sync import run_sync

SYNC = "gmail_sync"
ERROR_MESSAGES = {
    "CREDENTIALS_REVOKED": "L'autorisation Gmail a été révoquée ou a expiré. Reconnectez la boîte.",
    "MAILBOX_MISMATCH": "Le compte Gmail autorisé n'est pas la boîte attendue. Reconnectez la bonne boîte.",
    "RATE_LIMITED": "Gmail limite temporairement les requêtes. Nouvel essai automatique.",
    "GMAIL_UNAVAILABLE": "Gmail est momentanément indisponible. Nouvel essai automatique.",
    "NETWORK_ERROR": "Gmail est injoignable depuis MailFlow (réseau). Vérifiez la connexion Internet du poste.",
    "TOKEN_KEY_INVALID": "La clé de chiffrement ne permet pas de lire l'autorisation enregistrée. Reconnectez la boîte.",
    "GMAIL_DISABLED": "La connexion Gmail est désactivée dans la configuration.",
    "NOT_CONNECTED": "Aucune boîte Gmail n'est connectée.",
    "ATTEMPTS_EXHAUSTED": "La synchronisation a échoué après plusieurs essais.",
}


def error_message(code: str | None) -> str | None:
    if code is None:
        return None
    return ERROR_MESSAGES.get(code, "La synchronisation Gmail a échoué. Consultez les détails techniques.")


def account_for(session: Session, settings: Settings) -> GmailAccount | None:
    email = (settings.gmail_expected_mailbox or "").strip().lower()
    return session.execute(select(GmailAccount).where(GmailAccount.email == email)).scalar_one_or_none() if email else None


def status(session: Session, settings: Settings, user: str) -> dict[str, Any]:
    account = account_for(session, settings)
    active = None
    if account is not None:
        active = session.execute(select(Job.status).where(Job.account_id == account.id, Job.kind == SYNC,
                                                          Job.status.in_(("QUEUED", "RUNNING")))).scalars().first()
    connected = account is not None and account.status == "CONNECTED" and account.encrypted_refresh_token is not None
    return {
        "enabled": settings.gmail_enabled, "can_manage": settings.gmail_enabled and user in settings.admins,
        "expected_mailbox": settings.gmail_expected_mailbox, "public_origin": settings.public_origin,
        "connected": connected, "status": account.status if account else "NOT_CONNECTED",
        "mailbox": account.email if account else None, "scopes": account.scopes if account else [],
        "connected_at": account.connected_at.isoformat() if account and account.connected_at else None,
        "last_sync_started_at": account.last_sync_started_at.isoformat() if account and account.last_sync_started_at else None,
        "last_success_at": account.last_success_at.isoformat() if account and account.last_success_at else None,
        "last_error_code": account.last_error_code if account else None,
        "last_error": error_message(account.last_error_code) if account else None,
        "messages_imported": account.messages_imported if account else 0,
        "initial_sync_done": bool(account and account.history_id),
        "sync_in_progress": active is not None,
        "limits": {"initial": settings.gmail_initial_max_messages, "per_run": settings.gmail_sync_max_messages,
                   "label": settings.gmail_label},
    }


def enqueue_sync(session: Session, settings: Settings, account: GmailAccount, *, actor: str) -> int | None:
    active = session.execute(select(Job.id).where(Job.account_id == account.id, Job.kind == SYNC,
                                                  Job.status.in_(("QUEUED", "RUNNING")))).scalar_one_or_none()
    if active is not None:
        return active
    count = session.execute(select(func.count()).select_from(Job).where(Job.account_id == account.id)).scalar_one()
    stmt_id = jobs.enqueue(session, message_id=None, dedupe_key=f"{SYNC}:{account.id}:{count + 1}",
                           max_attempts=settings.job_max_attempts, kind=SYNC, account_id=account.id)
    audit.record(session, actor=actor, action="GMAIL_SYNC_REQUESTED", message_id=None, details={"job_id": stmt_id})
    return stmt_id


def maybe_enqueue_periodic(factory: sessionmaker[Session], settings: Settings) -> None:
    if not settings.gmail_enabled or settings.gmail_sync_interval_seconds <= 0:
        return
    with factory() as session, session.begin():
        account = account_for(session, settings)
        if account is None or account.status != "CONNECTED" or account.encrypted_refresh_token is None:
            return
        due = session.execute(select(func.now() - timedelta(seconds=settings.gmail_sync_interval_seconds))).scalar_one()
        if account.last_sync_started_at is None or account.last_sync_started_at < due:
            enqueue_sync(session, settings, account, actor=audit.SYSTEM_WORKER)


def default_reader(settings: Settings, refresh_token: str) -> GmailReader:
    try:
        session = oauth.refreshed_session(oauth.credentials_from_refresh_token(settings, refresh_token))
    except Exception as exc:  # noqa: BLE001 - google.auth RefreshError; never echo token details
        if "invalid_grant" in str(exc) or "unauthorized" in str(exc).lower():
            raise CredentialsRevoked() from None
        raise GmailApiError("NETWORK_ERROR", transient=True) from None
    return GmailReader(session)


def process_sync_job(factory: sessionmaker[Session], settings: Settings, job_id: int, attempt: int, max_attempts: int,
                     account_id: int, reader_factory: Callable[[Settings, str], GmailReader] | None = None) -> str:
    """Worker step for one leased gmail_sync job. Returns succeeded | retry | failed | lost_lease."""
    owner = settings.worker_id
    outcome, error = None, None
    with factory() as session, session.begin():
        account = session.get(GmailAccount, account_id)
        token_blob, cursor = account.encrypted_refresh_token, account.history_id
        account.last_sync_started_at = func.now()
    if not settings.gmail_enabled:
        error = GmailApiError("GMAIL_DISABLED", transient=False)
    elif attempt > max_attempts:
        error = GmailApiError("ATTEMPTS_EXHAUSTED", transient=False)
    elif token_blob is None:
        error = GmailApiError("NOT_CONNECTED", transient=False)
    else:
        try:
            refresh_token = TokenCipher.from_settings(settings).decrypt(token_blob)
            reader = (reader_factory or default_reader)(settings, refresh_token)
            outcome = run_sync(factory, settings, reader, cursor)
        except TokenCipherError:
            error = GmailApiError("TOKEN_KEY_INVALID", transient=False)
        except GmailApiError as exc:
            error = exc

    with factory() as session, session.begin():
        job = jobs.lock_owned(session, job_id, owner)
        account = session.get(GmailAccount, account_id, with_for_update=True)
        if outcome is not None:
            if job is None:
                return "lost_lease"  # messages already imported idempotently; the cursor is left to the new owner
            account.history_id, account.last_success_at, account.last_error_code = outcome.history_id, func.now(), None
            account.messages_imported += outcome.imported
            account.updated_at = func.now()
            job.status, job.finished_at, job.last_error = "SUCCEEDED", func.now(), None
            audit.record(session, actor=audit.SYSTEM_WORKER, action="GMAIL_SYNC_DONE", message_id=None,
                         details={"job_id": job_id, "mode": outcome.mode, "listed": outcome.listed,
                                  "imported": outcome.imported, "already_present": outcome.already_present})
            return "succeeded"
        assert error is not None
        account.last_error_code, account.updated_at = error.code, func.now()
        if error.code in ("CREDENTIALS_REVOKED", "TOKEN_KEY_INVALID"):
            account.status, account.encrypted_refresh_token = "REVOKED", None
        elif error.code == "MAILBOX_MISMATCH":
            account.status, account.encrypted_refresh_token = "ERROR", None
        if job is None:
            return "lost_lease"
        job.last_error, job.lease_owner, job.lease_expires_at, job.updated_at = error.code, None, None, func.now()
        if error.transient and attempt < max_attempts:
            delay = settings.job_backoff_base_seconds * (2 ** (attempt - 1))
            job.status, job.run_after = "QUEUED", func.now() + timedelta(seconds=min(delay, 300))
            return "retry"
        job.status, job.finished_at = "FAILED", func.now()
        audit.record(session, actor=audit.SYSTEM_WORKER, action="GMAIL_SYNC_FAILED", message_id=None,
                     details={"job_id": job_id, "error": error.code, "attempts": attempt})
        return "failed"
