"""HTTP API (FastAPI). Run: ``uvicorn mailflow_app.api:create_app --factory``.

Authentication in M1 is a development stub that fails closed: outside MAILFLOW_ENV=development, or without
MAILFLOW_DEV_AUTH_USER, every /api route except /api/health answers 401.
"""
from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from . import inbox
from .classification.effective import CORRECTABLE_FIELDS, CorrectionError
from .config import Settings, get_settings, validate_settings
from .db import make_engine, make_session_factory
from .gmail.routes import add_gmail_routes
from .taxonomy import INTENT_LABELS, REVIEW_REASON_LABELS, TRIAGE_LABELS, Taxonomy, load_taxonomy


class RedactOAuthCallback(logging.Filter):
    """uvicorn access log: drop the query string (authorization code, state) of the OAuth callback."""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) >= 3 and isinstance(args[2], str)                 and args[2].startswith("/api/gmail/oauth/callback"):
            record.args = (*args[:2], "/api/gmail/oauth/callback?[masqué]", *args[3:])
        return True


_access_logger = logging.getLogger("uvicorn.access")
if not any(isinstance(f, RedactOAuthCallback) for f in _access_logger.filters):
    _access_logger.addFilter(RedactOAuthCallback())


class CorrectionIn(BaseModel):
    version: int
    set: dict[str, Any] = Field(default_factory=dict)
    revert: list[str] = Field(default_factory=list)


class TriageIn(BaseModel):
    version: int
    state: str


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg: Settings = validate_settings(settings or get_settings())
    factory = make_session_factory(make_engine(cfg.database_url))
    taxonomy = load_taxonomy(cfg.taxonomy_path, cfg.priority_rules_path)
    app = FastAPI(title="MailFlow", version="0.1.0-m1", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings, app.state.factory, app.state.taxonomy = cfg, factory, taxonomy
    # Every route: reject unknown Host headers, so a rebinding hostile domain cannot read the inbox.
    app.add_middleware(TrustedHostMiddleware,
                       allowed_hosts=[h.strip() for h in cfg.allowed_hosts.split(",") if h.strip()])

    def get_session(request: Request) -> Iterator[Session]:
        session_factory: sessionmaker[Session] = request.app.state.factory
        with session_factory() as session:
            yield session

    def current_user(request: Request) -> str:
        s: Settings = request.app.state.settings
        if not (s.is_development and s.dev_auth_user):
            raise HTTPException(status_code=401, detail="Authentification requise")
        return s.dev_auth_user

    def tax(request: Request) -> Taxonomy:
        return request.app.state.taxonomy

    add_gmail_routes(app, cfg, get_session, current_user)

    @app.get("/api/health")
    def health(session: Session = Depends(get_session)) -> dict[str, str]:
        session.execute(text("SELECT 1"))
        return {"status": "ok"}

    @app.get("/api/me")
    def me(user: str = Depends(current_user)) -> dict[str, Any]:
        return {"user": user, "environment": cfg.env, "fictional_data_only": True, "provider": "mock"}

    @app.get("/api/taxonomy")
    def taxonomy_route(user: str = Depends(current_user), t: Taxonomy = Depends(tax)) -> dict[str, Any]:
        return {"version": t.version,
                "categories": [{"id": cid, **c} for cid, c in t.categories.items()],
                "priorities": [{"id": k, "label": v} for k, v in t.priority_labels.items()],
                "triage_states": [{"id": k, "label": v} for k, v in TRIAGE_LABELS.items()],
                "review_reasons": REVIEW_REASON_LABELS, "intents": INTENT_LABELS,
                "terminology_note": "Libellés de tri provisoires (« Trié ») : validation par l'équipe requise (Q-31)."}

    @app.get("/api/views")
    def views_route(user: str = Depends(current_user), session: Session = Depends(get_session),
                    t: Taxonomy = Depends(tax)) -> list[dict[str, Any]]:
        return inbox.counters(session, t)

    @app.get("/api/messages")
    def list_route(view: str = "tous", q: str | None = None, state: str | None = None,
                   limit: int = Query(200, ge=1, le=500), offset: int = Query(0, ge=0),
                   user: str = Depends(current_user), session: Session = Depends(get_session),
                   t: Taxonomy = Depends(tax)) -> dict[str, Any]:
        try:
            rows = inbox.list_messages(session, t, view_id=view, q=q, state=state, limit=limit, offset=offset)
        except inbox.NotFound:
            raise HTTPException(status_code=404, detail="Vue ou état de tri inconnu.") from None
        return {"items": [inbox.summary_of(m, cfg.gmail_expected_mailbox) for m in rows]}

    @app.get("/api/messages/{message_id}")
    def detail_route(message_id: int, user: str = Depends(current_user), session: Session = Depends(get_session),
                     t: Taxonomy = Depends(tax)) -> dict[str, Any]:
        try:
            return inbox.detail_of(session, inbox.get_message(session, message_id), t, cfg.gmail_expected_mailbox)
        except inbox.NotFound:
            raise HTTPException(status_code=404, detail="E-mail introuvable.") from None

    def _mutate(session: Session, t: Taxonomy, message_id: int, action) -> dict[str, Any]:
        try:
            with session.begin():
                action()
        except inbox.NotFound:
            raise HTTPException(status_code=404, detail="E-mail introuvable.") from None
        except inbox.StaleVersion:
            raise HTTPException(status_code=409,
                                detail="Cet e-mail a été modifié entre-temps. La version à jour est affichée ; vérifiez-la puis recommencez.") from None
        except CorrectionError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from None
        return inbox.detail_of(session, inbox.get_message(session, message_id), t, cfg.gmail_expected_mailbox)

    @app.patch("/api/messages/{message_id}/classification")
    def correct_route(message_id: int, body: CorrectionIn, user: str = Depends(current_user),
                      session: Session = Depends(get_session), t: Taxonomy = Depends(tax)) -> dict[str, Any]:
        if not body.set and not body.revert:
            raise HTTPException(status_code=422, detail="Aucune modification à enregistrer.")
        if (set(body.set) | set(body.revert)) - set(CORRECTABLE_FIELDS):
            raise HTTPException(status_code=422, detail="Ce champ ne peut pas être corrigé.")
        return _mutate(session, t, message_id, lambda: inbox.correct(
            session, t, message_id, expected_version=body.version, actor=user, set_fields=body.set,
            revert_fields=body.revert))

    @app.post("/api/messages/{message_id}/triage")
    def triage_route(message_id: int, body: TriageIn, user: str = Depends(current_user),
                     session: Session = Depends(get_session), t: Taxonomy = Depends(tax)) -> dict[str, Any]:
        return _mutate(session, t, message_id, lambda: inbox.set_triage(
            session, message_id, expected_version=body.version, actor=user, state=body.state))

    @app.post("/api/messages/{message_id}/reanalyse")
    def reanalyse_route(message_id: int, user: str = Depends(current_user), session: Session = Depends(get_session),
                        t: Taxonomy = Depends(tax)) -> dict[str, Any]:
        return _mutate(session, t, message_id, lambda: inbox.request_reanalysis(
            session, message_id, actor=user, max_attempts=cfg.job_max_attempts))

    return app
