"""Read-only Gmail REST client. Only GET requests to four read endpoints are possible; anything else raises
``ReadOnlyViolation`` before any network call. There is no send, modify, trash, delete, label or draft code path,
and attachment content (``messages/{id}/attachments``) is not reachable either."""
from __future__ import annotations

import re
from typing import Any, Protocol

API_ROOT = "https://gmail.googleapis.com/gmail/v1/users/me/"
_ALLOWED_PATHS = (
    re.compile(r"^profile$"),
    re.compile(r"^messages$"),
    re.compile(r"^messages/[0-9a-f]{1,32}$"),  # Gmail message ids are hexadecimal ("send" can never match)
    re.compile(r"^history$"),
)
_RATE_LIMIT_REASONS = {"rateLimitExceeded", "userRateLimitExceeded", "quotaExceeded", "backendError"}


class ReadOnlyViolation(RuntimeError):
    """A non-read Gmail operation was attempted (programming error)."""


class GmailApiError(Exception):
    """A Gmail call failed. ``code`` is stable and content-free; ``transient`` allows a bounded retry."""

    def __init__(self, code: str, *, transient: bool, status: int | None = None):
        super().__init__(code)
        self.code, self.transient, self.status = code, transient, status


class HistoryExpired(GmailApiError):
    def __init__(self):
        super().__init__("HISTORY_EXPIRED", transient=False, status=404)


class CredentialsRevoked(GmailApiError):
    def __init__(self):
        super().__init__("CREDENTIALS_REVOKED", transient=False, status=401)


class HttpSession(Protocol):
    def request(self, method: str, url: str, **kwargs: Any) -> Any: ...


def _reason(response: Any) -> str | None:
    try:
        errors = (response.json().get("error") or {}).get("errors") or []
        return errors[0].get("reason") if errors else None
    except Exception:  # noqa: BLE001
        return None


class GmailReader:
    def __init__(self, session: HttpSession, *, timeout: float = 30.0):
        self._session = session
        self._timeout = timeout

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if not any(p.match(path) for p in _ALLOWED_PATHS):
            raise ReadOnlyViolation(f"Gmail path not allowed: {path!r}")
        try:
            response = self._session.request("GET", API_ROOT + path, params=params or {}, timeout=self._timeout)
        except GmailApiError:
            raise
        except Exception as exc:  # noqa: BLE001 - network or token refresh failures; never echo details
            if "invalid_grant" in str(exc):
                raise CredentialsRevoked() from None
            raise GmailApiError("NETWORK_ERROR", transient=True) from None
        status = response.status_code
        if status == 200:
            return response.json()
        if status == 401:
            raise CredentialsRevoked()
        if status == 404 and path == "history":
            raise HistoryExpired()
        if status == 429 or (status == 403 and _reason(response) in _RATE_LIMIT_REASONS):
            raise GmailApiError("RATE_LIMITED", transient=True, status=status)
        if status >= 500:
            raise GmailApiError("GMAIL_UNAVAILABLE", transient=True, status=status)
        if status == 404:
            raise GmailApiError("MESSAGE_NOT_FOUND", transient=False, status=status)
        raise GmailApiError(f"GMAIL_HTTP_{status}", transient=False, status=status)

    def profile(self) -> dict[str, Any]:
        return self._get("profile")

    def list_message_ids(self, *, label: str, max_results: int, page_token: str | None) -> dict[str, Any]:
        params: dict[str, Any] = {"labelIds": label, "maxResults": max_results}
        if page_token:
            params["pageToken"] = page_token
        return self._get("messages", params)

    def get_message(self, message_id: str) -> dict[str, Any]:
        if not re.fullmatch(r"[0-9a-f]{1,32}", message_id or ""):
            raise ReadOnlyViolation("invalid Gmail message id")
        return self._get(f"messages/{message_id}", {"format": "full"})

    def list_history(self, *, start_history_id: str, label: str, page_token: str | None, max_results: int) -> dict[str, Any]:
        params: dict[str, Any] = {"startHistoryId": start_history_id, "historyTypes": "messageAdded", "labelId": label,
                                  "maxResults": max_results}
        if page_token:
            params["pageToken"] = page_token
        return self._get("history", params)
