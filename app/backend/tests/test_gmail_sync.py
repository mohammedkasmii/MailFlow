"""M2 synchronisation with a fake Gmail API (fictional data): initial/paginated/bounded import, duplicates,
incremental history, expired cursor recovery, MIME parsing, token refresh and revocation, retries, read-only
enforcement, and the AI boundary (real messages never reach a provider)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from sqlalchemy import func, select

from mailflow_app import jobs
from mailflow_app.api import create_app
from mailflow_app.gmail import mime, service
from mailflow_app.gmail.client import CredentialsRevoked, GmailReader, ReadOnlyViolation
from mailflow_app.gmail.crypto import TokenCipher
from mailflow_app.gmail.sync import MailboxMismatch, run_sync
from mailflow_app.models import Attachment, GmailAccount, Job, Message
from mailflow_app.worker import process_one

from .gmail_fakes import MAILBOX, FakeGmail, Resp, b64, gmail_message
from .test_gmail_oauth import KEY, REFRESH, gmail_settings


@pytest.fixture
def gs():
    return gmail_settings()


def fake_box(n=7, **kwargs):
    return FakeGmail([gmail_message(f"a{i:03d}", subject=f"Message fictif {i}", internal_ms=1_764_660_000_000 + i * 60_000)
                      for i in range(n, 0, -1)], **kwargs)


def connected_account(factory) -> int:
    with factory() as s, s.begin():
        account = GmailAccount(email=MAILBOX, status="CONNECTED", encrypted_refresh_token=TokenCipher(KEY).encrypt(REFRESH),
                               scopes=["https://www.googleapis.com/auth/gmail.readonly"])
        s.add(account)
        s.flush()
        jobs.enqueue(s, message_id=None, dedupe_key="gmail_sync:test:1", max_attempts=3, kind=service.SYNC,
                     account_id=account.id)
        return account.id


def run_job(factory, provider, taxonomy, settings, box, *, refresh_token_seen=None):
    def reader_factory(s, token):
        if refresh_token_seen is not None:
            refresh_token_seen.append(token)
        return box.reader()
    return process_one(factory, provider, taxonomy, settings, gmail_reader_factory=reader_factory)


def gmail_rows(factory):
    with factory() as s:
        return s.execute(select(Message).where(Message.source == "gmail").order_by(Message.received_at)).scalars().all()


# --------------------------------------------------------------------------------------------- synchronisation
def test_initial_sync_is_bounded_paginated_readonly_and_never_classified(factory, provider, taxonomy, gs):
    box = fake_box(7)
    connected_account(factory)
    seen = []
    assert run_job(factory, provider, taxonomy, gs, box, refresh_token_seen=seen) == "succeeded"
    assert seen == [REFRESH]  # decrypted only inside the worker
    rows = gmail_rows(factory)
    assert [m.external_id for m in rows] == ["a003", "a004", "a005", "a006", "a007"]  # 5 most recent, oldest first
    assert all(m.analysis_status == "NOT_ANALYSED" and m.thread_id == f"t{m.external_id}" for m in rows)
    list_calls = [p for m, u, p in box.calls if u.endswith("/messages")]
    assert len(list_calls) == 2 and [p["maxResults"] for p in list_calls] == [3, 2]  # page size 3, cap 5
    assert all(method == "GET" for method, _, _ in box.calls)
    with factory() as s:
        account = s.execute(select(GmailAccount)).scalar_one()
        classify_jobs = s.execute(select(func.count()).select_from(Job).where(Job.kind == "classify")).scalar_one()
    assert account.history_id == "5000" and account.messages_imported == 5 and account.last_success_at is not None
    assert classify_jobs == 0


def test_rerun_skips_known_messages_without_fetching_them(factory, provider, taxonomy, gs):
    box = fake_box(4)
    connected_account(factory)
    run_job(factory, provider, taxonomy, gs, box)
    with factory() as s, s.begin():  # force a second full listing (as after a cursor reset)
        s.execute(GmailAccount.__table__.update().values(history_id=None))
        jobs.enqueue(s, message_id=None, dedupe_key="gmail_sync:test:2", max_attempts=3, kind=service.SYNC,
                     account_id=s.execute(select(GmailAccount.id)).scalar_one())
    box.calls.clear()
    assert run_job(factory, provider, taxonomy, gs, box) == "succeeded"
    assert box.fetched_ids() == [] and len(gmail_rows(factory)) == 4


def test_incremental_sync_uses_history_and_respects_the_cap(factory, provider, taxonomy):
    gs = gmail_settings(gmail_sync_max_messages=2)
    box = fake_box(2)
    connected_account(factory)
    run_job(factory, provider, taxonomy, gs, box)
    for mid in ("b1", "b2", "b3"):
        box.messages[mid] = gmail_message(mid, subject=f"Nouveau {mid}")
    box.history_pages = [
        {"history": [{"id": "5001", "messagesAdded": [{"message": {"id": "b1"}}, {"message": {"id": "b1"}}]},
                     {"id": "5002", "messagesAdded": [{"message": {"id": "b2"}}]}], "nextPageToken": "1"},
        {"history": [{"id": "5003", "messagesAdded": [{"message": {"id": "b3"}}]}], "historyId": "5003"},
    ]
    with factory() as s, s.begin():
        jobs.enqueue(s, message_id=None, dedupe_key="gmail_sync:test:2", max_attempts=3, kind=service.SYNC,
                     account_id=s.execute(select(GmailAccount.id)).scalar_one())
    assert run_job(factory, provider, taxonomy, gs, box) == "succeeded"
    history_call = next(p for m, u, p in box.calls if u.endswith("/history"))
    assert history_call["startHistoryId"] == "5000" and history_call["historyTypes"] == "messageAdded"
    with factory() as s:
        assert s.execute(select(GmailAccount.history_id)).scalar_one() == "5002"  # stopped at the cap, after n2
    assert {m.external_id for m in gmail_rows(factory)} >= {"b1", "b2"} and "b3" not in box.fetched_ids()


def test_expired_history_cursor_recovers_with_a_bounded_relisting(factory, provider, taxonomy, gs):
    box = fake_box(3)
    connected_account(factory)
    run_job(factory, provider, taxonomy, gs, box)
    box.history_expired, box.history_id = True, "9000"
    box.messages["c1a7e"] = gmail_message("c1a7e", subject="Arrivé pendant l'interruption")
    box.order.insert(0, "c1a7e")
    with factory() as s, s.begin():
        jobs.enqueue(s, message_id=None, dedupe_key="gmail_sync:test:2", max_attempts=3, kind=service.SYNC,
                     account_id=s.execute(select(GmailAccount.id)).scalar_one())
    box.calls.clear()
    assert run_job(factory, provider, taxonomy, gs, box) == "succeeded"
    assert box.fetched_ids() == ["c1a7e"]  # the three known messages are not fetched again
    with factory() as s:
        assert s.execute(select(GmailAccount.history_id)).scalar_one() == "9000"


# --------------------------------------------------------------------------------------------- errors and retries
def test_rate_limit_and_server_errors_are_retried_then_succeed(factory, provider, taxonomy, gs):
    box = fake_box(2)
    box.failures = [Resp(429), Resp(403, {"error": {"errors": [{"reason": "userRateLimitExceeded"}]}})]
    connected_account(factory)
    assert run_job(factory, provider, taxonomy, gs, box) == "retry"
    assert run_job(factory, provider, taxonomy, gs, box) == "retry"
    assert run_job(factory, provider, taxonomy, gs, box) == "succeeded"
    assert len(gmail_rows(factory)) == 2


def test_persistent_failure_is_bounded_and_explained(factory, provider, taxonomy, gs):
    box = fake_box(2)
    box.failures = [Resp(503)] * 10
    connected_account(factory)
    results = [run_job(factory, provider, taxonomy, gs, box) for _ in range(4)]
    assert results == ["retry", "retry", "failed", "idle"]
    with factory() as s:
        st = service.status(s, gs, "Testeur")
    assert st["last_error_code"] == "GMAIL_UNAVAILABLE" and "indisponible" in st["last_error"] and st["connected"]


def test_revoked_credentials_stop_the_sync_and_clear_the_token(factory, provider, taxonomy, gs):
    connected_account(factory)

    def revoked(settings, token):
        raise CredentialsRevoked()

    assert process_one(factory, provider, taxonomy, gs, gmail_reader_factory=revoked) == "failed"
    with factory() as s:
        account = s.execute(select(GmailAccount)).scalar_one()
        st = service.status(s, gs, "Testeur")
    assert account.status == "REVOKED" and account.encrypted_refresh_token is None
    assert not st["connected"] and "révoquée" in st["last_error"]


def test_token_refresh_and_invalid_grant(gs, monkeypatch):
    def ok(self, request):
        self.token = "ya29.fictional-refreshed"
    monkeypatch.setattr(Credentials, "refresh", ok)
    assert isinstance(service.default_reader(gs, REFRESH), GmailReader)

    def bad(self, request):
        raise RefreshError("invalid_grant: Token has been expired or revoked.", {"error": "invalid_grant"})
    monkeypatch.setattr(Credentials, "refresh", bad)
    with pytest.raises(CredentialsRevoked):
        service.default_reader(gs, REFRESH)


def test_unexpected_mailbox_during_sync_is_refused(factory, provider, taxonomy, gs):
    connected_account(factory)
    box = fake_box(2, email="other@mailflow-test.example")
    assert run_job(factory, provider, taxonomy, gs, box) == "failed"
    assert gmail_rows(factory) == [] and box.fetched_ids() == []
    with factory() as s:
        assert s.execute(select(GmailAccount.status)).scalar_one() == "ERROR"
    with pytest.raises(MailboxMismatch):
        run_sync(factory, gs, box.reader(), None)


# --------------------------------------------------------------------------------------------- MIME
def test_mime_parsing_charsets_html_recipients_quotes_and_attachment_metadata():
    html = ('<html><head><style>p{}</style><script>alert(1)</script></head><body><p>Bonjour,</p>'
            '<p>Voir la <b>pièce</b> jointe.</p><img src="https://track.example/pixel.gif" width=1></body></html>')
    msg = {"id": "abc", "threadId": "t1", "internalDate": "1764660000000", "payload": {
        "mimeType": "multipart/mixed", "headers": [
            {"name": "Subject", "value": "=?UTF-8?B?" + "RGV2aXMgw6AgdmFsaWRlcg==" + "?="},
            {"name": "From", "value": "=?ISO-8859-1?Q?Garage_R=E9sidence?= <garage@fictif.example>"},
            {"name": "To", "value": f"Contact <{MAILBOX}>, autre@fictif.example"},
            {"name": "Cc", "value": "copie@fictif.example"}],
        "parts": [
            {"mimeType": "multipart/alternative", "headers": [], "filename": "", "parts": [
                {"mimeType": "text/html", "headers": [{"name": "Content-Type", "value": "text/html; charset=UTF-8"}],
                 "filename": "", "body": {"data": b64(html)}}]},
            {"mimeType": "application/pdf", "filename": "devis_fictif.pdf",
             "headers": [{"name": "Content-Disposition", "value": "attachment; filename=devis_fictif.pdf"}],
             "body": {"attachmentId": "ANGjdJ-fictional", "size": 48213}}]}}
    item = mime.parse_message(msg)
    assert item["subject"] == "Devis à valider" and item["sender_name"] == "Garage Résidence"
    assert item["body_text"] == "Bonjour,\n\nVoir la pièce jointe."  # no script, style, image or URL
    assert "track.example" not in str(item) and "alert" not in item["body_text"]
    assert item["attachments"] == [{"filename": "devis_fictif.pdf", "mime_type": "application/pdf", "size_bytes": 48213}]
    assert [(r["kind"], r["email"]) for r in item["recipients"]] == [("to", MAILBOX), ("to", "autre@fictif.example"),
                                                                    ("cc", "copie@fictif.example")]
    assert item["received_at"].startswith("2025-12-02T") or item["received_at"].startswith("2025-12-")

    latin = gmail_message("1a7", body="placeholder")
    latin["payload"]["parts"][0] = {"mimeType": "text/plain", "filename": "",
                                    "headers": [{"name": "Content-Type", "value": "text/plain; charset=ISO-8859-1"}],
                                    "body": {"data": b64("Réparation terminée.\r\n\r\nLe 01/12 a écrit :\r\n> ancien", "latin-1")}}
    parsed = mime.parse_message(latin)
    assert parsed["body_text"] == "Réparation terminée." and parsed["quoted_history"].startswith("Le 01/12 a écrit :")


def test_attachment_content_is_never_requested(factory, provider, taxonomy, gs):
    box = FakeGmail([gmail_message("a771", extra_parts=[{"mimeType": "image/jpeg", "filename": "photo.jpg", "headers": [],
                                                         "body": {"attachmentId": "A1", "size": 1024}}])])
    connected_account(factory)
    run_job(factory, provider, taxonomy, gs, box)
    assert not any("attachments" in u for _, u, _ in box.calls)
    with factory() as s:
        att = s.execute(select(Attachment)).scalar_one()
    assert (att.filename, att.mime_type, att.size_bytes) == ("photo.jpg", "image/jpeg", 1024)


# --------------------------------------------------------------------------------------------- read-only + AI boundary
def test_gmail_client_refuses_every_write_path_before_any_network_call():
    box = FakeGmail([])
    reader = box.reader()
    for path in ("messages/abc/modify", "messages/send", "messages/abc/trash", "messages/batchModify", "drafts",
                 "labels", "messages/abc/attachments/x", "settings/filters", "../messages/send"):
        with pytest.raises(ReadOnlyViolation):
            reader._get(path)
    assert box.calls == []
    source = "\n".join(Path(p).read_text(encoding="utf-8") for p in
                       Path(__file__).resolve().parents[1].joinpath("mailflow_app", "gmail").glob("*.py"))
    for forbidden in ("/send", "/modify", "/trash", "batchModify", "drafts", "/untrash", "users.labels", '"PATCH"',
                      '"PUT"', '"DELETE"', "gmail.modify\"", "gmail.send"):
        assert forbidden not in source, forbidden
    assert re.findall(r'request\("(\w+)"', source) == ["GET"]


def test_real_messages_never_reach_an_ai_provider(factory, taxonomy, gs):
    calls = []

    class SpyProvider:
        name = "spy"

        def classify(self, email, *, attempt):
            calls.append(email)
            raise AssertionError("provider must not be called for real e-mail")

    box = fake_box(2)
    connected_account(factory)
    run_job(factory, SpyProvider(), taxonomy, gs, box)
    rows = gmail_rows(factory)
    with factory() as s, s.begin():  # even a forged classification job is blocked before the provider
        jobs.enqueue(s, message_id=rows[0].id, dedupe_key="classify:forged", max_attempts=3)
    assert process_one(factory, SpyProvider(), taxonomy, gs) == "blocked"
    assert calls == [] and gmail_rows(factory)[0].analysis_status == "NOT_ANALYSED"
    with TestClient(create_app(gs), base_url="http://localhost:18080") as c:
        r = c.post(f"/api/messages/{rows[0].id}/reanalyse")
        assert r.status_code == 422 and "M3" in r.json()["detail"]
        listed = {m["external_id"]: m for m in c.get("/api/messages").json()["items"]}
        assert listed["a001"]["source"] == "gmail" and listed["a001"]["analysis_status"] == "NOT_ANALYSED"
        assert listed["a001"]["gmail_url"] == f"https://mail.google.com/mail/?authuser=contact%40mailflow-test.example#all/a001"
        verify = {m["external_id"] for m in c.get("/api/messages?view=a_verifier").json()["items"]}
        assert "a001" not in verify and "a001" in {m["external_id"] for m in c.get("/api/messages?view=a_traiter").json()["items"]}
