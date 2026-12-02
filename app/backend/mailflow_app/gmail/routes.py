"""Gmail connection endpoints. Mailbox authorization (OAuth) is separate from MailFlow user authentication: only
MailFlow administrators (MAILFLOW_ADMIN_USERS) may start, complete, synchronise or disconnect, and only when
MAILFLOW_GMAIL_ENABLED=true. Tokens never appear in any response; the browser only receives redirects."""
from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, datetime, timedelta
from typing import Any, Callable
from urllib.parse import urlparse

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import audit
from ..config import Settings
from ..models import GmailAccount, OAuthState
from . import oauth, service
from .client import GmailApiError, GmailReader
from .crypto import TokenCipher

COOKIE = "mf_gmail_oauth_state"
COOKIE_PATH = "/api/gmail/oauth"


def fetch_profile(access_token: str) -> dict[str, Any]:
    """Identity check right after authorization (gmail.readonly allows users.getProfile)."""
    return GmailReader(oauth.access_token_session(access_token)).profile()


def _hash(state: str) -> str:
    return hashlib.sha256(state.encode()).hexdigest()


def add_gmail_routes(app: FastAPI, cfg: Settings, get_session: Callable, current_user: Callable) -> None:
    def admin(user: str = Depends(current_user)) -> str:
        if not cfg.gmail_enabled:
            raise HTTPException(status_code=403, detail="La connexion Gmail est désactivée dans la configuration.")
        if user not in cfg.admins:
            raise HTTPException(status_code=403, detail="Seul un administrateur MailFlow peut gérer la connexion Gmail.")
        return user

    def same_origin(request: Request) -> None:
        origin = request.headers.get("origin")
        expected_host = urlparse(cfg.public_origin).hostname
        host = (request.headers.get("host") or "").split(":")[0]
        if (origin and origin.rstrip("/") != cfg.public_origin.rstrip("/")) or host != expected_host:
            raise HTTPException(status_code=409, detail=f"Pour gérer la connexion Gmail, ouvrez MailFlow à l'adresse "
                                                        f"{cfg.public_origin} (adresse déclarée chez Google).")

    @app.get("/api/gmail/status")
    def gmail_status(user: str = Depends(current_user), session: Session = Depends(get_session)) -> dict[str, Any]:
        return service.status(session, cfg, user)

    @app.post("/api/gmail/connect")
    def gmail_connect(request: Request, user: str = Depends(admin), session: Session = Depends(get_session)):
        same_origin(request)
        url, state, verifier = oauth.authorization_request(cfg)
        cipher = TokenCipher.from_settings(cfg)
        with session.begin():
            session.execute(delete(OAuthState).where(OAuthState.expires_at < datetime.now(UTC)))
            session.add(OAuthState(state_hash=_hash(state), encrypted_code_verifier=cipher.encrypt(verifier),
                                   created_by=user, expires_at=datetime.now(UTC) + timedelta(seconds=cfg.oauth_state_ttl_seconds)))
            audit.record(session, actor=user, action="GMAIL_CONNECT_STARTED", message_id=None, details={})
        response = JSONResponse({"authorization_url": url})
        response.set_cookie(COOKIE, state, max_age=cfg.oauth_state_ttl_seconds, httponly=True, samesite="lax",
                            secure=cfg.cookie_secure, path=COOKIE_PATH)
        return response

    @app.get("/api/gmail/oauth/callback")
    def gmail_callback(request: Request, user: str = Depends(current_user), session: Session = Depends(get_session)):
        def done(code: str | None) -> RedirectResponse:
            response = RedirectResponse("/?gmail=connected" if code is None else f"/?gmail=error&code={code}", status_code=303)
            response.delete_cookie(COOKIE, path=COOKIE_PATH)
            return response

        if not cfg.gmail_enabled:
            return done("GMAIL_DISABLED")
        if user not in cfg.admins:
            return done("NOT_ALLOWED")
        params = request.query_params
        state, cookie = params.get("state") or "", request.cookies.get(COOKIE) or ""
        if not state or not cookie or not hmac.compare_digest(state, cookie):
            return done("STATE_INVALID")
        with session.begin():
            row = session.execute(select(OAuthState).where(OAuthState.state_hash == _hash(state))
                                  .with_for_update()).scalar_one_or_none()
            if row is None or row.created_by != user:
                return done("STATE_INVALID")
            if row.used_at is not None:
                return done("STATE_REUSED")
            row.used_at = datetime.now(UTC)  # single use, whatever happens next
            if row.expires_at < datetime.now(UTC):
                return done("STATE_EXPIRED")
            verifier = TokenCipher.from_settings(cfg).decrypt(row.encrypted_code_verifier)
        if params.get("error"):
            return done("ACCESS_DENIED" if params.get("error") == "access_denied" else "AUTHORIZATION_ERROR")
        if not params.get("code"):
            return done("CODE_MISSING")
        try:
            tokens = oauth.exchange_code(cfg, params["code"], verifier)
        except oauth.OAuthError as exc:
            return done(exc.code)
        if not tokens.refresh_token:
            oauth.revoke(tokens.access_token)
            return done("NO_REFRESH_TOKEN")
        try:
            profile = fetch_profile(tokens.access_token)
        except GmailApiError:
            oauth.revoke(tokens.refresh_token)
            return done("PROFILE_FAILED")
        expected = (cfg.gmail_expected_mailbox or "").strip().lower()
        if (profile.get("emailAddress") or "").strip().lower() != expected:
            oauth.revoke(tokens.refresh_token)  # never keep access to an unexpected mailbox
            with session.begin():
                audit.record(session, actor=user, action="GMAIL_CONNECT_REJECTED", message_id=None,
                             details={"reason": "MAILBOX_MISMATCH"})
            return done("MAILBOX_MISMATCH")
        with session.begin():
            account = service.account_for(session, cfg)
            if account is None:
                account = GmailAccount(email=expected, status="CONNECTED")
                session.add(account)
            account.encrypted_refresh_token = TokenCipher.from_settings(cfg).encrypt(tokens.refresh_token)
            account.scopes, account.status = sorted(tokens.scopes), "CONNECTED"
            account.connected_by, account.connected_at, account.last_error_code = user, datetime.now(UTC), None
            account.updated_at = datetime.now(UTC)
            audit.record(session, actor=user, action="GMAIL_CONNECTED", message_id=None,
                         details={"mailbox": expected, "scopes": sorted(tokens.scopes)})
        return done(None)

    @app.post("/api/gmail/sync")
    def gmail_sync(request: Request, user: str = Depends(admin), session: Session = Depends(get_session)):
        same_origin(request)
        with session.begin():
            account = service.account_for(session, cfg)
            if account is None or account.status != "CONNECTED" or account.encrypted_refresh_token is None:
                raise HTTPException(status_code=409, detail="Aucune boîte Gmail n'est connectée.")
            service.enqueue_sync(session, cfg, account, actor=user)
        return service.status(session, cfg, user)

    @app.post("/api/gmail/disconnect")
    def gmail_disconnect(request: Request, user: str = Depends(admin), session: Session = Depends(get_session)):
        same_origin(request)
        with session.begin():
            account = service.account_for(session, cfg)
            if account is None or account.encrypted_refresh_token is None:
                raise HTTPException(status_code=409, detail="Aucune boîte Gmail n'est connectée.")
            refresh_token = TokenCipher.from_settings(cfg).decrypt(account.encrypted_refresh_token)
            account.encrypted_refresh_token, account.status, account.updated_at = None, "DISCONNECTED", datetime.now(UTC)
            audit.record(session, actor=user, action="GMAIL_DISCONNECTED", message_id=None, details={})
        revoked = oauth.revoke(refresh_token)
        return {**service.status(session, cfg, user), "revoked_at_google": revoked}
