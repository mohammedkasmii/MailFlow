"""In-memory fake of the Gmail REST API (fictional data only). It records every call so tests can prove that only
read endpoints were used. No network."""
from __future__ import annotations

import base64
import re
from typing import Any

from mailflow_app.gmail.client import GmailReader

MAILBOX = "contact@mailflow-test.example"


def b64(text: str, charset: str = "utf-8") -> str:
    return base64.urlsafe_b64encode(text.encode(charset)).decode().rstrip("=")


def gmail_message(mid: str, *, subject: str = "Sujet fictif", sender: str = "Garage Fictif <garage@fictif.example>",
                  body: str = "Bonjour,\nCeci est un message fictif.", thread: str | None = None,
                  internal_ms: int = 1_764_660_000_000, extra_parts: list | None = None, to: str = MAILBOX,
                  cc: str | None = None) -> dict[str, Any]:
    headers = [{"name": "Subject", "value": subject}, {"name": "From", "value": sender}, {"name": "To", "value": to}]
    if cc:
        headers.append({"name": "Cc", "value": cc})
    parts = [{"mimeType": "text/plain", "headers": [{"name": "Content-Type", "value": "text/plain; charset=UTF-8"}],
              "body": {"data": b64(body), "size": len(body)}, "filename": ""}] + (extra_parts or [])
    return {"id": mid, "threadId": thread or f"t{mid}", "internalDate": str(internal_ms), "labelIds": ["INBOX"],
            "payload": {"mimeType": "multipart/mixed", "headers": headers, "parts": parts, "filename": ""}}


class Resp:
    def __init__(self, status: int, payload: dict[str, Any] | None = None):
        self.status_code, self._payload = status, payload or {}

    def json(self) -> dict[str, Any]:
        return self._payload


class FakeGmail:
    def __init__(self, messages: list[dict[str, Any]], *, history_id: str = "5000", email: str = MAILBOX):
        self.messages = {m["id"]: m for m in messages}
        self.order = [m["id"] for m in messages]  # newest first, like Gmail
        self.history_id, self.email = history_id, email
        self.history_pages: list[dict[str, Any]] | None = None
        self.history_expired = False
        self.failures: list[Resp] = []          # responses returned (in order) before normal behaviour
        self.calls: list[tuple[str, str, dict]] = []

    def request(self, method: str, url: str, params: dict | None = None, timeout: float | None = None) -> Resp:
        params = params or {}
        self.calls.append((method, url, dict(params)))
        if self.failures:
            return self.failures.pop(0)
        path = url.split("/gmail/v1/users/me/")[1]
        if path == "profile":
            return Resp(200, {"emailAddress": self.email, "historyId": self.history_id})
        if path == "messages":
            start = int(params.get("pageToken") or 0)
            size = int(params["maxResults"])
            ids = self.order[start:start + size]
            body: dict[str, Any] = {"messages": [{"id": i, "threadId": self.messages[i]["threadId"]} for i in ids]}
            if start + size < len(self.order):
                body["nextPageToken"] = str(start + size)
            return Resp(200, body)
        if path == "history":
            if self.history_expired:
                return Resp(404, {"error": {"code": 404, "message": "Requested entity was not found."}})
            index = int(params.get("pageToken") or 0)
            return Resp(200, (self.history_pages or [{"historyId": self.history_id}])[index])
        match = re.fullmatch(r"messages/(\w+)", path)
        if match and match.group(1) in self.messages:
            return Resp(200, self.messages[match.group(1)])
        return Resp(404, {"error": {"code": 404}})

    def reader(self) -> GmailReader:
        return GmailReader(self)

    def fetched_ids(self) -> list[str]:
        return [u.rsplit("/", 1)[1] for m, u, p in self.calls if re.search(r"/messages/\w+$", u)]
