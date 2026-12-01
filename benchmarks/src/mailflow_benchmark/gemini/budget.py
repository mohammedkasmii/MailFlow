"""Experiment budget: authorisation, worst-case reservation, reconciliation and audit ledger (Phase 4.5.1).

Specification: docs/BUDGET_RESERVATION_SPEC.md. Summary:
- A live experiment needs a valid ``LiveAuthorization`` (positive finite ceiling, named authoriser,
  reference, experiment id, verified dataset digest, allowed models, validity date). Zero, negative,
  missing or malformed values are refused before any live client can be constructed.
- One ``ExperimentBudget`` is shared by every configuration, model, retry and escalation call.
- Before EVERY potentially billable attempt the worst-case cost is reserved (``worst_case_cost_usd``):
  an input upper bound priced at the highest input price of any price period of the model, plus
  ``max_output_tokens`` priced at the highest output price (thinking is billed as output and is assumed
  to count toward ``max_output_tokens``; the smoke test verifies this). Cached-input discounts are ignored.
  A request whose bound cannot be computed is refused.
- A reservation is replaced by the computed cost only with reliable usage (HTTP 200, a completed or
  incomplete interaction, input/output/thought token counts reported). Otherwise the full reservation
  is retained as spent (timeouts, transport errors, 4xx/5xx, unparseable bodies, missing usage).
- If a reconciled cost exceeds its reservation, the budget halts: the bound assumption failed.
- The ledger is append-only JSON lines with a SHA-256 hash chain. It is replayed on start, so a
  restart cannot reset spending; a reservation left open by a crash is retained as spent. The ceiling of
  an existing ledger cannot change. An exclusive lock file prevents two processes using one ledger.
- Ledger records are content-free: ids, model names, token counts and amounts only.
These are application-side controls. They are not a guarantee of the amount Google finally invoices.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import threading
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .pricing import MODELS, PricePeriod

INPUT_MARGIN_TOKENS = 2048           # request envelope, role markers, schema wrapper
SCHEMA_EXPANSION_FACTOR = 3          # the provider may render the schema more verbosely than its JSON bytes
MAX_BOUNDED_INPUT_TOKENS = 200_000   # above this, tiered or long-context pricing is not modelled: refuse
MAX_OUTPUT_TOKENS_LIMIT = 65_536
HARD_CEILING_USD = 50.0              # tooling limit; a larger ceiling needs a code change and review


class BudgetError(RuntimeError):
    """Spending refused or authorisation invalid (content-free message)."""


def _positive_finite(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


@dataclass(frozen=True)
class LiveAuthorization:
    experiment_id: str
    ceiling_usd: float
    authorised_by: str
    authorisation_reference: str
    dataset_sha256: str
    allowed_models: tuple[str, ...]
    valid_until: str  # ISO date, inclusive

    def __post_init__(self):
        if not _positive_finite(self.ceiling_usd):
            raise BudgetError("Live spending ceiling must be a positive finite amount")
        if self.ceiling_usd > HARD_CEILING_USD:
            raise BudgetError("Ceiling above the hard limit of this benchmark tooling")
        for name in ("experiment_id", "authorised_by", "authorisation_reference", "valid_until"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise BudgetError(f"Authorisation field '{name}' is missing")
        if (not isinstance(self.dataset_sha256, str) or len(self.dataset_sha256) != 64
                or any(c not in "0123456789abcdef" for c in self.dataset_sha256)):
            raise BudgetError("Authorisation must name the verified dataset SHA-256")
        if (not isinstance(self.allowed_models, tuple) or not self.allowed_models
                or not set(self.allowed_models) <= set(MODELS)):
            raise BudgetError("Authorisation must list known models only")
        try:
            until = date.fromisoformat(self.valid_until)
        except ValueError:
            raise BudgetError("Authorisation validity date is malformed") from None
        if until < datetime.now(timezone.utc).date():
            raise BudgetError("Authorisation has expired")

    @classmethod
    def from_file(cls, path: Path) -> "LiveAuthorization":
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            return cls(experiment_id=data["experiment_id"], ceiling_usd=data["ceiling_usd"],
                       authorised_by=data["authorised_by"],
                       authorisation_reference=data["authorisation_reference"],
                       dataset_sha256=data["dataset_sha256"], allowed_models=tuple(data["allowed_models"]),
                       valid_until=data["valid_until"])
        except (OSError, ValueError, KeyError, TypeError):
            raise BudgetError("Authorisation file is missing or malformed") from None


# -- bounds ------------------------------------------------------------------------------------------
def input_upper_bound(*, system: str, user: str, schema_json: str) -> int:
    """Upper bound on billed input tokens (assumption verified by the smoke test).

    A token covers at least one UTF-8 byte, so the byte count bounds the text; the schema is multiplied
    by SCHEMA_EXPANSION_FACTOR and a fixed margin covers the request envelope.
    """
    return (len(system.encode("utf-8")) + len(user.encode("utf-8"))
            + SCHEMA_EXPANSION_FACTOR * len(schema_json.encode("utf-8")) + INPUT_MARGIN_TOKENS)


def worst_case_cost_usd(model: str, input_upper_tokens: int, max_output_tokens: int) -> float:
    if model not in MODELS:
        raise BudgetError("Cannot bound cost: unknown model")
    if not isinstance(input_upper_tokens, int) or isinstance(input_upper_tokens, bool) or input_upper_tokens <= 0:
        raise BudgetError("Cannot bound cost: input size unknown")
    if input_upper_tokens > MAX_BOUNDED_INPUT_TOKENS:
        raise BudgetError("Cannot bound cost: input above the modelled price tier")
    if (not isinstance(max_output_tokens, int) or isinstance(max_output_tokens, bool)
            or not 0 < max_output_tokens <= MAX_OUTPUT_TOKENS_LIMIT):
        raise BudgetError("Cannot bound cost: output limit missing or out of range")
    periods = MODELS[model].prices
    return (input_upper_tokens * max(p.input for p in periods)
            + max_output_tokens * max(p.output for p in periods)) / 1e6


def billing_prices(model: str, on: date) -> PricePeriod:
    """Highest prices effective on the day before, of, or after ``on`` (time-zone boundary of billing)."""
    days = [(on + timedelta(days=d)).isoformat() for d in (-1, 0, 1)]
    periods = [p for p in MODELS[model].prices for d in days
               if (p.start is None or p.start <= d) and (p.end is None or d <= p.end)]
    if not periods:
        raise BudgetError("No price period for the billing date")
    return PricePeriod(None, None, max(p.input for p in periods), max(p.output for p in periods),
                       max(p.cached_input for p in periods), max(p.cache_storage_per_hour for p in periods))


REQUIRED_USAGE = ("input_tokens", "output_tokens", "thought_tokens")


def reliable_usage(http_status: int | None, status: str, usage: dict | None) -> bool:
    """Usage is trusted only for an HTTP 200 interaction with input, output and thought counts reported."""
    if http_status != 200 or status not in ("completed_json", "invalid_json", "truncated"):
        return False
    if not isinstance(usage, dict) or not set(REQUIRED_USAGE) <= set(usage.get("_reported", ())):
        return False
    return all(isinstance(usage.get(k), int) and not isinstance(usage.get(k), bool) and usage[k] >= 0
               for k in (*REQUIRED_USAGE, "cached_tokens"))


def usage_cost_usd(prices: PricePeriod, usage: dict) -> float:
    cached = min(usage.get("cached_tokens", 0), usage["input_tokens"])
    return ((usage["input_tokens"] - cached) * prices.input + cached * prices.cached_input
            + (usage["output_tokens"] + usage["thought_tokens"]) * prices.output) / 1e6


def inspect_ledger(path: Path) -> dict:
    """Read-only manual-reconciliation aid: verify the hash chain and summarise, WITHOUT writing anything.

    Raises BudgetError if the ledger is missing, unparseable or its chain is broken. Unsettled reservations
    are listed (they count as spent at any restart). Tail truncation remains undetectable (see spec).
    """
    path = Path(path)
    if not path.exists():
        raise BudgetError("Ledger is missing")
    prev, spent, outstanding, events, ids = "0" * 64, 0.0, {}, [], set()
    halted = ceiling = None
    for line in path.read_bytes().decode("utf-8").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            raise BudgetError("Ledger is corrupt") from None
        body = {k: v for k, v in e.items() if k != "sha256"}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()
        if e.get("prev_sha256") != prev or e.get("sha256") != digest:
            raise BudgetError("Ledger hash chain is broken: a record was edited, inserted or removed")
        prev = digest
        ids.add(e.get("experiment_id"))
        events.append(e["event"])
        if e["event"] == "open":
            ceiling = e["ceiling_usd"]
        elif e["event"] == "reserve":
            outstanding[e["reservation_id"]] = e["amount_usd"]
        elif e["event"] in ("reconcile_actual", "retain_uncertain"):
            outstanding.pop(e["reservation_id"], None)
            spent += e["charged_usd"]
        elif e["event"] == "halt":
            halted = e["reason"]
    if len(ids) != 1 or ceiling is None or not events or events[0] != "open":
        raise BudgetError("Ledger is inconsistent (experiment id or opening record)")
    return {"experiment_id": ids.pop(), "ceiling_usd": ceiling, "records": len(events),
            "settled_spent_usd": round(spent, 8), "unsettled_reservations_usd": round(sum(outstanding.values()), 8),
            "unsettled_reservation_ids": sorted(outstanding), "halted": halted,
            "event_counts": {k: events.count(k) for k in sorted(set(events))}, "last_sha256": prev}


# -- budget --------------------------------------------------------------------------------------------
class ExperimentBudget:
    """Shared, persistent, thread-safe spending controller for one authorised experiment."""

    LEDGER_MODES = ("open_or_resume", "new", "resume")

    def __init__(self, experiment_id: str, ceiling_usd: float, ledger_path: Path, *, clock=None, today=None,
                 mode: str = "open_or_resume"):
        """``mode``: "new" refuses an existing ledger (supervised runs: never silently resume or recreate);
        "resume" refuses a missing ledger; "open_or_resume" creates or replays (offline tooling)."""
        if mode not in self.LEDGER_MODES:
            raise BudgetError("Unknown ledger mode")
        self._mode = mode
        if not _positive_finite(ceiling_usd) or ceiling_usd > HARD_CEILING_USD:
            raise BudgetError("Budget ceiling must be a positive finite amount within the tooling limit")
        if not isinstance(experiment_id, str) or not experiment_id.strip():
            raise BudgetError("Budget needs an experiment id")
        self.experiment_id, self.ceiling = experiment_id, float(ceiling_usd)
        self.ledger_path = Path(ledger_path)
        self._lock_path = self.ledger_path.with_name(self.ledger_path.name + ".lock")
        self._mutex = threading.Lock()
        self._clock = clock or (lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
        self._today = today or (lambda: datetime.now(timezone.utc).date())
        self.spent = 0.0
        self.outstanding: dict[str, float] = {}
        self._used: set[str] = set()  # every reservation id ever written: ids are never reused
        self.halted: str | None = None
        self.session = 0  # increments at every open/resume; prefixes reservation ids so audits stay unambiguous
        self._prev = "0" * 64
        self._acquire_process_lock()
        try:
            self._replay()
        except Exception:
            self.close()
            raise

    @classmethod
    def for_authorisation(cls, auth: LiveAuthorization, ledger_path: Path, **kw) -> "ExperimentBudget":
        return cls(auth.experiment_id, auth.ceiling_usd, ledger_path, **kw)

    # -- process lock --------------------------------------------------------------------------------
    def _acquire_process_lock(self) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(self._lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise BudgetError("Ledger is locked by another run (or a crashed run: inspect, then remove the lock)") from None
        os.write(fd, str(os.getpid()).encode("ascii"))
        os.close(fd)
        self._locked = True

    def close(self) -> None:
        if getattr(self, "_locked", False):
            self._locked = False
            try:
                self._lock_path.unlink()
            except FileNotFoundError:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # -- ledger ----------------------------------------------------------------------------------------
    def _replay(self) -> None:
        if self.ledger_path.exists() and self._mode == "new":
            raise BudgetError("Ledger already exists: a previous or interrupted run needs manual reconciliation")
        if not self.ledger_path.exists():
            if self._mode == "resume":
                raise BudgetError("Expected ledger is missing: stop and reconcile manually; never recreate it")
            self._write({"event": "open", "ceiling_usd": self.ceiling})
            self.session = 1
            return
        for line in self.ledger_path.read_bytes().decode("utf-8").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                raise BudgetError("Ledger is corrupt") from None
            body = {k: v for k, v in e.items() if k != "sha256"}
            digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()
            if e.get("prev_sha256") != self._prev or e.get("sha256") != digest:
                raise BudgetError("Ledger hash chain is broken: a record was edited, inserted or removed")
            self._prev = digest
            if e.get("experiment_id") != self.experiment_id:
                raise BudgetError("Ledger belongs to another experiment")
            kind = e["event"]
            if kind in ("open", "resume"):
                self.session += 1
            if kind == "open" and abs(e["ceiling_usd"] - self.ceiling) > 1e-12:
                raise BudgetError("Ledger ceiling differs: a new ceiling needs a new experiment id")
            if kind == "reserve":
                self.outstanding[e["reservation_id"]] = e["amount_usd"]
                self._used.add(e["reservation_id"])
            elif kind in ("reconcile_actual", "retain_uncertain"):
                self.outstanding.pop(e["reservation_id"], None)
                self.spent += e["charged_usd"]
            elif kind == "halt":
                self.halted = e["reason"]
        for rid in sorted(self.outstanding):  # crash between reserve and settle: retain the reservation
            amount = self.outstanding.pop(rid)
            self.spent += amount
            self._write({"event": "retain_uncertain", "reservation_id": rid, "charged_usd": amount,
                         "reason": "unreconciled_at_restart"})
        self.session += 1
        self._write({"event": "resume", "spent_usd": round(self.spent, 8), "halted": self.halted})

    def _write(self, event: dict) -> None:
        record = {"experiment_id": self.experiment_id, "at": self._clock(), "prev_sha256": self._prev, **event}
        record["sha256"] = self._prev = hashlib.sha256(json.dumps(record, sort_keys=True).encode("utf-8")).hexdigest()
        with self.ledger_path.open("ab") as f:
            f.write((json.dumps(record, sort_keys=True) + "\n").encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())

    # -- operations --------------------------------------------------------------------------------------
    @property
    def remaining(self) -> float:
        return self.ceiling - self.spent - sum(self.outstanding.values())

    def reserve(self, *, reservation_id: str, model: str, input_upper_tokens: int, max_output_tokens: int) -> float:
        amount = worst_case_cost_usd(model, input_upper_tokens, max_output_tokens)
        with self._mutex:
            if not getattr(self, "_locked", False):
                raise BudgetError("Budget is closed")
            if self.halted:
                raise BudgetError("Budget is halted")
            if not isinstance(reservation_id, str) or not reservation_id or reservation_id in self._used:
                raise BudgetError("Duplicate or invalid reservation id")
            if amount > self.remaining + 1e-12:
                self._write({"event": "refuse", "reservation_id": reservation_id, "model": model,
                             "amount_usd": round(amount, 8), "remaining_usd": round(self.remaining, 8)})
                raise BudgetError("Insufficient remaining budget for the worst-case cost of this attempt")
            self.outstanding[reservation_id] = amount
            self._used.add(reservation_id)
            self._write({"event": "reserve", "reservation_id": reservation_id, "model": model,
                         "input_upper_tokens": input_upper_tokens, "max_output_tokens": max_output_tokens,
                         "amount_usd": amount})
        return amount

    def settle(self, *, reservation_id: str, model: str, http_status: int | None, status: str,
               usage: dict | None, max_output_tokens: int | None = None) -> tuple[float, bool]:
        """Return (charged_usd, reconciled). Unreliable usage keeps the whole reservation as spent."""
        with self._mutex:
            if reservation_id not in self.outstanding:
                raise BudgetError("Unknown reservation")
            reserved = self.outstanding.pop(reservation_id)
            if usage is not None and reliable_usage(http_status, status, usage):
                actual = usage_cost_usd(billing_prices(model, self._today()), usage)
                over_tokens = (max_output_tokens is not None
                               and usage["output_tokens"] + usage["thought_tokens"] > max_output_tokens)
                exceeded = actual > reserved + 1e-12
                self.spent += actual
                self._write({"event": "reconcile_actual", "reservation_id": reservation_id, "model": model,
                             "reserved_usd": reserved, "charged_usd": actual,
                             "usage": {k: usage[k] for k in (*REQUIRED_USAGE, "cached_tokens")},
                             "exceeded_reservation": exceeded, "output_bound_violated": over_tokens})
                if exceeded or over_tokens:
                    self.halted = "bound_assumption_failed"
                    self._write({"event": "halt", "reason": self.halted})
                return actual, True
            self.spent += reserved
            self._write({"event": "retain_uncertain", "reservation_id": reservation_id, "model": model,
                         "charged_usd": reserved, "http_status": http_status, "status": status,
                         "reason": "billing_uncertain"})
            return reserved, False
