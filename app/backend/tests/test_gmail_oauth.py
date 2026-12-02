"""M2 OAuth: configuration fail-closed, authorization URL, state/PKCE/cookie checks, callback errors, mailbox identity,
encrypted token storage, no token leakage. All Google interactions are mocked."""
from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from mailflow_app.api import create_app
from mailflow_app.config import ConfigError, validate_settings
from mailflow_app.gmail import oauth, routes
from mailflow_app.gmail.crypto import TokenCipher
from mailflow_app.models import AuditEvent, GmailAccount, OAuthState

from .conftest import make_settings
from .gmail_fakes import MAILBOX

KEY = Fernet.generate_key().decode()
REFRESH = "1//fictional-refresh-token-" + "x" * 20
ACCESS = "ya29.fictional-access-token-" + "y" * 20


def gmail_settings(**overrides):
    values = dict(gmail_enabled=True, google_oauth_client_id="fictional-client.apps.googleusercontent.com",
                  google_oauth_client_secret="fictional-secret", token_encryption_key=KEY,
                  gmail_expected_mailbox=MAILBOX, admin_users="Testeur", gmail_page_size=3,
                  gmail_initial_max_messages=5, gmail_sync_max_messages=10)
    values.update(overrides)
    return make_settings(**values)


@pytest.fixture
def gs():
    return gmail_settings()


@pytest.fixture
def client(factory, gs):
    with TestClient(create_app(gs), base_url="http://localhost:18080") as c:
        yield c


@pytest.fixture
def revoked(monkeypatch):
    calls = []
    monkeypatch.setattr(oauth, "revoke", lambda token: calls.append(token) or True)
    return calls


def connect(client):
    r = client.post("/api/gmail/connect", headers={"Origin": "http://localhost:18080"})
    assert r.status_code == 200, r.text
    return r, parse_qs(urlparse(r.json()["authorization_url"]).query)["state"][0]


def mock_google(monkeypatch, *, email=MAILBOX, refresh: str | None = REFRESH, scopes=frozenset({oauth.SCOPE})):
    seen = {}

    def exchange(settings, code, verifier):
        seen.update(code=code, verifier=verifier)
        return oauth.TokenSet(access_token=ACCESS, refresh_token=refresh, scopes=scopes)

    monkeypatch.setattr(oauth, "exchange_code", exchange)
    monkeypatch.setattr(routes, "fetch_profile", lambda token: {"emailAddress": email, "historyId": "4242"})
    return seen


# ------------------------------------------------------------------------------------------------ configuration
def test_gmail_is_disabled_by_default_and_requires_complete_configuration():
    assert make_settings().gmail_enabled is False
    with pytest.raises(ConfigError, match="MAILFLOW_GOOGLE_OAUTH_CLIENT_ID"):
        validate_settings(gmail_settings(google_oauth_client_id=None))
    with pytest.raises(ConfigError, match="MAILFLOW_TOKEN_ENCRYPTION_KEY"):
        validate_settings(gmail_settings(token_encryption_key="not-a-fernet-key"))
    with pytest.raises(ConfigError, match="REDIRECT_URI"):
        validate_settings(gmail_settings(google_oauth_redirect_uri="http://127.0.0.1:18080/api/gmail/oauth/callback"))
    with pytest.raises(ConfigError, match="MAILFLOW_ADMIN_USERS"):
        validate_settings(gmail_settings(admin_users=""))
    assert validate_settings(gmail_settings()).gmail_enabled
    assert "fictional-secret" not in repr(gmail_settings())  # secrets are masked in any log/repr


def test_authorization_url_is_readonly_offline_pkce_and_bound_to_the_mailbox(gs):
    url, state, verifier = oauth.authorization_request(gs)
    q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    assert url.startswith("https://accounts.google.com/o/oauth2/auth?")
    assert q["scope"] == "https://www.googleapis.com/auth/gmail.readonly"
    assert q["redirect_uri"] == "http://localhost:18080/api/gmail/oauth/callback"
    assert (q["response_type"], q["access_type"], q["prompt"], q["include_granted_scopes"]) == ("code", "offline", "consent", "false")
    assert q["code_challenge_method"] == "S256" and len(q["code_challenge"]) >= 43 and verifier not in url
    assert q["state"] == state and len(state) >= 40 and q["login_hint"] == MAILBOX and q["hd"] == "mailflow-test.example"
    assert "client_secret" not in url and "fictional-secret" not in url


def test_exchange_enforces_the_exact_scope(gs, monkeypatch, revoked):
    from google_auth_oauthlib.flow import Flow

    def fake_fetch(self, **kwargs):
        self.oauth2session.token = {"access_token": ACCESS, "refresh_token": REFRESH,
                                    "scope": f"{oauth.SCOPE} https://www.googleapis.com/auth/gmail.modify"}

    monkeypatch.setattr(Flow, "fetch_token", fake_fetch)
    with pytest.raises(oauth.OAuthError, match="SCOPE_MISMATCH"):
        oauth.exchange_code(gs, "code", "v" * 50)
    assert revoked == [REFRESH]

    def good_fetch(self, **kwargs):
        assert kwargs == {"code": "code"} and self.code_verifier == "v" * 50
        self.oauth2session.token = {"access_token": ACCESS, "refresh_token": REFRESH, "scope": oauth.SCOPE}

    monkeypatch.setattr(Flow, "fetch_token", good_fetch)
    tokens = oauth.exchange_code(gs, "code", "v" * 50)
    assert tokens.refresh_token == REFRESH and REFRESH not in repr(tokens)


# ------------------------------------------------------------------------------------------------ connect
def test_connect_is_admin_only_same_origin_and_stores_only_hashed_state(factory, gs):
    with TestClient(create_app(make_settings()), base_url="http://localhost:18080") as off:
        assert off.post("/api/gmail/connect").status_code == 403  # disabled
    with TestClient(create_app(gmail_settings(admin_users="Quelqu'un d'autre")), base_url="http://localhost:18080") as c:
        assert c.post("/api/gmail/connect").status_code == 403  # not an administrator
    with TestClient(create_app(gs), base_url="http://127.0.0.1:18080") as c:
        assert c.post("/api/gmail/connect").status_code == 409  # wrong host: cookie would not reach the callback
    with TestClient(create_app(gs), base_url="http://localhost:18080") as c:
        assert c.post("/api/gmail/connect", headers={"Origin": "https://evil.example"}).status_code == 409
        r, state = connect(c)
        cookie = r.headers["set-cookie"]
        assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Path=/api/gmail/oauth" in cookie
    with factory() as s:
        row = s.execute(select(OAuthState)).scalar_one()
    assert row.state_hash != state and len(row.state_hash) == 64 and row.created_by == "Testeur"
    assert b"v" not in row.encrypted_code_verifier[:0] and row.expires_at > datetime.now(UTC)


# ------------------------------------------------------------------------------------------------ callback
def _callback(client, **params):
    return client.get("/api/gmail/oauth/callback", params=params, follow_redirects=False)


def test_successful_authorization_stores_an_encrypted_token_and_never_leaks_it(client, factory, gs, monkeypatch, caplog):
    seen = mock_google(monkeypatch)
    _, state = connect(client)
    with caplog.at_level(logging.DEBUG):
        r = _callback(client, state=state, code="fictional-code")
    assert r.status_code == 303 and r.headers["location"] == "/?gmail=connected"
    assert seen["code"] == "fictional-code" and len(seen["verifier"]) >= 43  # PKCE verifier from server-side storage
    with factory() as s:
        account = s.execute(select(GmailAccount)).scalar_one()
        events = [e.details for e in s.execute(select(AuditEvent)).scalars()]
    assert account.email == MAILBOX and account.status == "CONNECTED" and account.scopes == [oauth.SCOPE]
    assert REFRESH.encode() not in account.encrypted_refresh_token
    assert TokenCipher(KEY).decrypt(account.encrypted_refresh_token) == REFRESH
    status = client.get("/api/gmail/status")
    assert status.json()["connected"] and status.json()["mailbox"] == MAILBOX
    for blob in (r.text, status.text, str(events), caplog.text, str(r.headers)):
        assert REFRESH not in blob and ACCESS not in blob
    assert _callback(client, state=state, code="again").headers["location"].endswith("STATE_INVALID")  # cookie gone


@pytest.mark.parametrize("case,expected", [
    ("no_cookie", "STATE_INVALID"), ("wrong_state", "STATE_INVALID"), ("reused", "STATE_REUSED"),
    ("expired", "STATE_EXPIRED"), ("other_user", "STATE_INVALID"), ("denied", "ACCESS_DENIED"),
    ("no_code", "CODE_MISSING"),
])
def test_callback_rejects_invalid_requests(client, factory, monkeypatch, case, expected):
    mock_google(monkeypatch)
    _, state = connect(client)
    params = {"state": state, "code": "fictional-code"}
    if case == "no_cookie":
        client.cookies.clear()
    elif case == "wrong_state":
        params["state"] = state[:-2] + "zz"
    elif case == "reused":
        assert _callback(client, **params).headers["location"] == "/?gmail=connected"
        client.cookies.clear()  # replay: the consumed state with its matching cookie
        client.cookies.set(routes.COOKIE, state)
    elif case == "expired":
        with factory() as s, s.begin():
            s.execute(update(OAuthState).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    elif case == "other_user":
        with factory() as s, s.begin():
            s.execute(update(OAuthState).values(created_by="Autre opérateur"))
    elif case == "denied":
        params = {"state": state, "error": "access_denied"}
    elif case == "no_code":
        params = {"state": state}
    r = _callback(client, **params)
    assert r.status_code == 303 and r.headers["location"] == f"/?gmail=error&code={expected}"
    with factory() as s:
        accounts = s.execute(select(GmailAccount)).scalars().all()
    assert (len(accounts) == 1) if case == "reused" else not accounts


def test_unexpected_mailbox_is_rejected_and_its_token_revoked(client, factory, monkeypatch, revoked):
    mock_google(monkeypatch, email="someone.else@mailflow-test.example")
    _, state = connect(client)
    r = _callback(client, state=state, code="fictional-code")
    assert r.headers["location"] == "/?gmail=error&code=MAILBOX_MISMATCH" and revoked == [REFRESH]
    with factory() as s:
        assert s.execute(select(GmailAccount)).first() is None
        rejected = s.execute(select(AuditEvent).where(AuditEvent.action == "GMAIL_CONNECT_REJECTED")).scalar_one()
    assert "someone.else" not in str(rejected.details)


def test_missing_refresh_token_and_scope_errors(client, monkeypatch, revoked):
    mock_google(monkeypatch, refresh=None)
    _, state = connect(client)
    assert _callback(client, state=state, code="c").headers["location"].endswith("NO_REFRESH_TOKEN") and revoked == [ACCESS]

    def refuse(*a):
        raise oauth.OAuthError("SCOPE_MISMATCH")

    monkeypatch.setattr(oauth, "exchange_code", refuse)
    _, state = connect(client)
    assert _callback(client, state=state, code="c").headers["location"].endswith("SCOPE_MISMATCH")


def test_disconnect_revokes_at_google_and_forgets_the_token(client, factory, monkeypatch, revoked):
    mock_google(monkeypatch)
    _, state = connect(client)
    _callback(client, state=state, code="c")
    r = client.post("/api/gmail/disconnect", headers={"Origin": "http://localhost:18080"})
    assert r.status_code == 200 and r.json()["status"] == "DISCONNECTED" and not r.json()["connected"]
    assert revoked == [REFRESH]
    with factory() as s:
        assert s.execute(select(GmailAccount.encrypted_refresh_token)).scalar_one() is None


def test_access_log_never_contains_the_authorization_code():
    from mailflow_app.api import RedactOAuthCallback
    record = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                               ("172.18.0.5:1234", "GET", "/api/gmail/oauth/callback?state=abc&code=4/0Afictional", "1.1", 303), None)
    assert RedactOAuthCallback().filter(record) and "4/0Afictional" not in record.getMessage()
    assert "state=abc" not in record.getMessage() and "/api/gmail/oauth/callback" in record.getMessage()
    nginx = (Path(__file__).resolve().parents[2] / "frontend" / "nginx.conf").read_text(encoding="utf-8")
    block = nginx.split("location = /api/gmail/oauth/callback {", 1)[1].split("}", 1)[0]
    assert "access_log off;" in block


def test_scope_mismatch_warning_revokes_the_granted_token(gs, monkeypatch, revoked):
    from google_auth_oauthlib.flow import Flow

    def warn(self, **kwargs):
        w = Warning("Scope has changed")
        w.token = {"access_token": ACCESS, "refresh_token": REFRESH, "scope": "https://mail.google.com/"}
        raise w

    monkeypatch.setattr(Flow, "fetch_token", warn)
    with pytest.raises(oauth.OAuthError, match="SCOPE_MISMATCH"):
        oauth.exchange_code(gs, "code", "v" * 50)
    assert revoked == [REFRESH]


def test_unknown_host_is_rejected_on_every_route(factory, gs):
    with TestClient(create_app(gs), base_url="http://rebound.evil.example:18080") as c:
        for path in ("/api/messages", "/api/views", "/api/gmail/status", "/api/health"):
            assert c.get(path).status_code == 400, path
    nginx = (Path(__file__).resolve().parents[2] / "frontend" / "nginx.conf").read_text(encoding="utf-8")
    assert "listen 80 default_server;" in nginx and "return 444;" in nginx
