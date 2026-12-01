"""Gemini Interactions API adapter (offline-first).

Request shape as documented on 2026-12-01 (https://aistudio.google.com/docs/interactions and
/docs/structured-output): POST {ENDPOINT}, header ``x-goog-api-key``, body with ``model``,
``system_instruction``, ``input``, ``response_format`` {type, mime_type, schema},
``generation_config`` {thinking_level, max_output_tokens} and ``store: false`` (paid-tier stored
interactions are otherwise kept 55 days). Temperature is not sent: Gemini 3.6+ ignores it.

Safety properties:
- No network access unless the caller passes a mock transport (tests) or a ``LiveGrant`` produced by
  ``execution.authorise_live`` (valid authorisation + verified dataset + shared budget). Phase 4.5.1:
  ``allow_live`` was removed; a boolean alone never authorises inference.
- Phase 4.5.2: budget reservation is INTERNAL and MANDATORY on the live path. The client takes the budget
  from its sealed ``LiveGrant`` at every attempt, computes the worst-case bound from the exact system text,
  user text and schema it is about to send, and transmits only after the reservation has been durably
  written (fsync) to the ledger. Callers cannot supply hooks or budgets on the live path. The grant also
  caps the number of HTTP attempts. A model outside the grant is refused before any request.
- The API key is read from the environment only; it is never part of results, logs or errors.
- Retries are bounded and only for transient failures (429, 500, 502, 503, 504, timeouts).
- Results carry content-free status codes; response bodies are never logged.
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field

import httpx

from .budget import BudgetError, ExperimentBudget, input_upper_bound

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/interactions"
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})


class LiveCallsDisabled(RuntimeError):
    """Raised when a client would reach the network without explicit authorisation."""


PROVIDER_MESSAGE_LIMIT = 300
_REDACTIONS = (
    (re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)\bbearer\s+\S+"), "Bearer [REDACTED]"),
    (re.compile(r"(?i)(bearer|x-goog-api-key|api[_-]?key|authorization)\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[REDACTED_EMAIL]"),
    (re.compile(r"\"[^\"]{41,}\"|'[^']{41,}'"), '"[REDACTED_TEXT]"'),  # long quoted fragments may echo input
)


def sanitize_provider_text(text, secrets=(), limit: int = PROVIDER_MESSAGE_LIMIT) -> str | None:
    """Content-safe provider error text: control characters removed, whitespace collapsed, secrets, key-like
    tokens, e-mail addresses and long quoted fragments redacted, then truncated to ``limit`` characters."""
    if text is None:
        return None
    text = " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", str(text)).split())
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[REDACTED_KEY]")
    for pattern, replacement in _REDACTIONS:
        text = pattern.sub(replacement, text)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def provider_error(payload, secrets=()) -> tuple[str | None, str | None]:
    """(code, message) from a provider error body: ``{"error": {"code"|"status", "message"}}`` or flat.
    The raw body is never returned or stored."""
    if not isinstance(payload, dict):
        return None, None
    err = payload.get("error") if isinstance(payload.get("error"), dict) else payload
    code = err.get("code") if err.get("code") not in (None, "") else err.get("status")
    return (sanitize_provider_text(code, secrets, 60) if code is not None else None,
            sanitize_provider_text(err.get("message"), secrets))


def schema_text(schema: dict) -> str:
    """Canonical text of a schema for the input bound (same bytes as output_schema.gemini.json)."""
    return json.dumps(schema, ensure_ascii=False, indent=2) + "\n"


@dataclass
class ModelCall:
    request_id: str
    model: str
    status: str                      # completed_json | invalid_json | truncated | model_failed | http_error | timeout | unexpected
    parsed: dict | None = None
    usage: dict = field(default_factory=dict)
    latency_seconds: float = 0.0
    attempts: int = 0
    http_status: int | None = None
    interaction_id: str | None = None
    budget_refused: bool = False
    attempt_limited: bool = False
    provider_error_code: str | None = None     # sanitised, length-limited (see sanitize_provider_text)
    provider_error_message: str | None = None
    reserved_usd: float | None = None     # None = no budget attached (offline only)
    charged_usd: float | None = None
    reconciled: list = field(default_factory=list)


def build_request(model: str, system: str, user: str, schema: dict, thinking_level: str, max_output_tokens: int) -> dict:
    return {
        "model": model,
        "store": False,
        "system_instruction": system,
        "input": user,
        "response_format": {"type": "text", "mime_type": "application/json", "schema": schema},
        "generation_config": {"thinking_level": thinking_level, "max_output_tokens": max_output_tokens},
    }


USAGE_FIELDS = {"input_tokens": "total_input_tokens", "output_tokens": "total_output_tokens",
                "thought_tokens": "total_thought_tokens", "cached_tokens": "total_cached_tokens"}


def normalise_usage(usage) -> dict:
    """Token counts (absent = 0) plus ``_reported``: the fields the provider actually reported as integers.

    Budget reconciliation trusts usage only when input, output and thought counts were reported
    (budget.reliable_usage); an absent field is never silently priced as zero.
    """
    usage = usage if isinstance(usage, dict) else {}
    out: dict = {}
    reported = []
    for name, api in USAGE_FIELDS.items():
        value = usage.get(api)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            out[name] = value
            reported.append(name)
        else:
            out[name] = 0
    out["_reported"] = reported
    return out


def extract_text(body: dict) -> str:
    parts = []
    for step in body.get("steps", []) or []:
        if step.get("type") == "model_output":
            parts += [c.get("text", "") for c in step.get("content", []) if c.get("type") == "text"]
    return "".join(parts)


class GeminiInteractionsClient:
    def __init__(self, *, transport: httpx.BaseTransport | None = None, live_grant=None,
                 budget: ExperimentBudget | None = None, api_key_env: str = "GEMINI_API_KEY",
                 endpoint: str = ENDPOINT, sleep=time.sleep, clock=time.perf_counter):
        """Live: ``live_grant`` only (its sealed budget is used). Offline: a mock ``transport`` and, optionally,
        an ``ExperimentBudget`` for accounting tests."""
        self.live = transport is None
        if self.live:
            self._live_grant_or_refuse(live_grant)
            if budget is not None:
                raise LiveCallsDisabled("A live client takes its budget from the grant only")
        else:
            if live_grant is not None:
                raise LiveCallsDisabled("A live grant cannot be combined with a mock transport")
            if budget is not None and not isinstance(budget, ExperimentBudget):
                raise LiveCallsDisabled("Offline accounting needs an ExperimentBudget")
        self._grant = live_grant
        self._offline_budget = budget
        self._sent = 0
        key = os.environ.get(api_key_env)
        if not key:
            raise ValueError(f"Environment variable {api_key_env} is not set (keys are never hardcoded)")
        self._headers = {"x-goog-api-key": key, "content-type": "application/json"}
        self._endpoint = endpoint
        self._http = httpx.Client(transport=transport) if transport is not None else httpx.Client()
        self._sleep, self._clock = sleep, clock

    @staticmethod
    def _live_grant_or_refuse(grant):
        from .execution import LiveGrant  # local import: execution does not depend on the adapter
        if not (isinstance(grant, LiveGrant) and grant.is_valid() and isinstance(grant.budget, ExperimentBudget)):
            raise LiveCallsDisabled("Live Gemini calls need a LiveGrant from authorise_live; pass a mock transport offline")
        return grant

    @property
    def grant(self):
        return self._grant

    @property
    def budget(self) -> ExperimentBudget | None:
        """The budget charged by this client: the grant's (live) or the offline accounting budget."""
        return self._live_grant_or_refuse(self._grant).budget if self.live else self._offline_budget

    @property
    def requests_sent(self) -> int:
        return self._sent

    def close(self) -> None:
        self._http.close()

    def call(self, *, request_id: str, model: str, system: str, user: str, schema: dict, thinking_level: str,
             max_output_tokens: int, timeout_seconds: float, max_retries: int, backoff_seconds: float) -> ModelCall:
        grant = self._live_grant_or_refuse(self._grant) if self.live else None
        if grant is not None and model not in grant.models:
            raise LiveCallsDisabled("Model not allowed by the live grant")
        budget = grant.budget if grant is not None else self._offline_budget
        body = build_request(model, system, user, schema, thinking_level, max_output_tokens)
        result = ModelCall(request_id=request_id, model=model, status="unexpected")
        if budget is not None:
            result.reserved_usd = result.charged_usd = 0.0
            upper = input_upper_bound(system=system, user=user, schema_json=schema_text(schema))
        started = self._clock()
        for attempt in range(max_retries + 1):
            if grant is not None and self._sent >= grant.max_attempts:
                result.attempt_limited = True
                if attempt == 0:
                    result.status = "not_run_attempt_limit"
                break
            reservation_id = None
            if budget is not None:
                reservation_id = f"s{budget.session}-{request_id}-a{attempt}"
                try:  # durable (fsync) reservation BEFORE any byte is transmitted
                    result.reserved_usd += budget.reserve(reservation_id=reservation_id, model=model,
                                                          input_upper_tokens=upper,
                                                          max_output_tokens=max_output_tokens)
                except (BudgetError, OSError):
                    result.budget_refused = True
                    if attempt == 0:
                        result.status = "not_run_budget"
                    break
            self._sent += 1
            result.attempts = attempt + 1
            result.usage, result.interaction_id, result.parsed = {}, None, None
            result.provider_error_code = result.provider_error_message = None
            retry = False
            try:
                response = self._http.post(self._endpoint, headers=self._headers, json=body, timeout=timeout_seconds)
            except httpx.TimeoutException:
                result.status, result.http_status, retry = "timeout", None, True
            except httpx.TransportError:
                result.status, result.http_status, retry = "http_error", None, True
            else:
                result.http_status = response.status_code
                if response.status_code == 200:
                    self._parse(response, result)
                else:
                    result.status = "http_error"
                    retry = response.status_code in RETRY_STATUSES
                    try:  # never reuse ``body``: it is the request sent again on a retry
                        error_payload = response.json()
                    except ValueError:
                        error_payload = None
                    result.provider_error_code, result.provider_error_message = provider_error(
                        error_payload, (self._headers["x-goog-api-key"],))
            if budget is not None:
                charged, ok = budget.settle(reservation_id=reservation_id, model=model,
                                            http_status=result.http_status, status=result.status,
                                            usage=result.usage or None, max_output_tokens=max_output_tokens)
                result.charged_usd += charged
                result.reconciled.append(ok)
                if budget.halted:
                    break
            if not retry:
                break
            if attempt < max_retries:
                self._sleep(backoff_seconds * (2 ** attempt))
        result.latency_seconds = self._clock() - started
        return result

    @staticmethod
    def _parse(response: httpx.Response, result: ModelCall) -> None:
        try:
            GeminiInteractionsClient._parse_body(response, result)
        except (AttributeError, TypeError, KeyError):  # unexpected response structure
            result.parsed, result.status = None, "unexpected"

    @staticmethod
    def _parse_body(response: httpx.Response, result: ModelCall) -> None:
        try:
            payload = response.json()
        except ValueError:
            result.status = "unexpected"
            return
        if not isinstance(payload, dict):
            result.status = "unexpected"
            return
        result.interaction_id = payload.get("id") if isinstance(payload.get("id"), str) else None
        result.usage = normalise_usage(payload.get("usage"))
        status = payload.get("status")
        if status == "incomplete":
            result.status = "truncated"
            return
        if status != "completed":
            result.status = "model_failed" if status == "failed" else "unexpected"
            return
        try:
            parsed = json.loads(extract_text(payload))
        except ValueError:
            result.status = "invalid_json"
            return
        result.parsed, result.status = (parsed, "completed_json") if isinstance(parsed, dict) else (None, "invalid_json")
