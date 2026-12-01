"""Phase 4.5.1: spending ceiling, live execution boundary, EVAL2 dataset and mocked smoke test (offline)."""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import tempfile
import threading
from pathlib import Path

import httpx
import pytest

from mailflow_benchmark import synthetic_boundary
from mailflow_benchmark.gemini import adapter as adapter_mod
from mailflow_benchmark.gemini import execution as execution_mod
from mailflow_benchmark.gemini.adapter import GeminiInteractionsClient, LiveCallsDisabled, normalise_usage
from mailflow_benchmark.gemini.budget import (BudgetError, ExperimentBudget, LiveAuthorization, billing_prices,
                                              input_upper_bound, inspect_ledger, usage_cost_usd,
                                              worst_case_cost_usd)
from mailflow_benchmark.gemini.config import ExperimentConfig
from mailflow_benchmark.gemini.execution import (ExecutionBoundaryError, LiveGrant, VerifiedDataset, authorise_live,
                                                 verify_dataset)
from mailflow_benchmark.gemini.harness import VARIANTS_DIR, gate, run_benchmark, run_experiment
from mailflow_benchmark.output_contract import output_violations
from mailflow_benchmark.synthetic_boundary import (REVIEWED_SCOPES, RegisteredDataset, SyntheticRegistry,
                                                   UnregisteredDatasetError)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "benchmarks" / "tools"))
import build_studio_package as pkg  # noqa: E402
import run_gemini_smoke as smoke  # noqa: E402

DATA = ROOT / "benchmarks/data/phase4_5_1"
EVAL2 = DATA / "eval2_facts_dataset.json"
HELD = DATA / "eval2_security_held.json"
SMOKE_CASE = DATA / "smoke_case.json"
LITE, FLASH = "gemini-3.5-flash-lite", "gemini-3.8-flash"
USAGE = {"total_input_tokens": 9000, "total_output_tokens": 800, "total_thought_tokens": 100, "total_cached_tokens": 0}
SCHEMA = json.loads((ROOT / "workspace-studio/OUTPUT_SCHEMA.json").read_text(encoding="utf-8"))
TAX = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
SUB_PARENT = {s["id"]: c["id"] for c in TAX["categories"] for s in c["subcategories"]}


@pytest.fixture(autouse=True)
def fake_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key-not-a-secret")


def _ok(expected, usage=USAGE):
    return httpx.Response(200, json={"id": "v1_mock", "status": "completed", "usage": usage,
                                     "steps": [{"type": "model_output",
                                                "content": [{"type": "text", "text": json.dumps(expected)}]}]})


def _ref(request):
    body = json.loads(request.content)
    payload = re.search(r"<email_non_fiable>\n(.*)\n</email_non_fiable>", body["input"], re.S).group(1)
    return json.loads(payload)["message_ref"]


def _config(eid="T", model=LITE, level="minimal", **kw):
    return ExperimentConfig(**{"experiment_id": eid, "model": model, "prompt_variant": "compact", "thinking_level": level,
                               "max_retries": 0, "backoff_seconds": 0.0, **kw})


def _fixture_dataset(path=SMOKE_CASE):
    return verify_dataset(path, "facts", SyntheticRegistry.for_test_fixture(path, "facts", entry_points={"gemini_harness"}))


def _expected(dataset):
    return {c["case_id"]: c["expected"] for c in dataset.cases()}


def _budget(tmp_path, ceiling=0.25, name="ledger.jsonl", eid="EXP"):
    return ExperimentBudget(eid, ceiling, tmp_path / name, clock=lambda: "t")


def _events(budget):
    return [json.loads(x)["event"] for x in budget.ledger_path.read_text(encoding="utf-8").splitlines()]


# ===================================================================== 1. authorisation and ceiling
@pytest.mark.parametrize("ceiling", [0, 0.0, -1, float("nan"), float("inf"), None, "1.0", True, 51])
def test_zero_negative_missing_or_invalid_ceiling_is_refused(tmp_path, ceiling):
    with pytest.raises(BudgetError):
        LiveAuthorization("E", ceiling, "owner", "ref", "a" * 64, (LITE,), "2099-12-31")
    with pytest.raises(BudgetError):
        ExperimentBudget("E", ceiling, tmp_path / "l.jsonl")
    assert not (tmp_path / "l.jsonl").exists()


@pytest.mark.parametrize("field,value", [("authorised_by", ""), ("authorisation_reference", " "), ("experiment_id", ""),
                                         ("dataset_sha256", "abc"), ("allowed_models", ()),
                                         ("allowed_models", ("gemini-9",)), ("valid_until", "2020-01-01"),
                                         ("valid_until", "soon")])
def test_incomplete_authorisation_is_refused(field, value):
    base = dict(experiment_id="E", ceiling_usd=1.0, authorised_by="owner", authorisation_reference="ref",
                dataset_sha256="a" * 64, allowed_models=(LITE,), valid_until="2099-12-31")
    with pytest.raises(BudgetError):
        LiveAuthorization(**{**base, field: value})


def test_authorisation_file_missing_or_malformed_is_refused(tmp_path):
    with pytest.raises(BudgetError):
        LiveAuthorization.from_file(tmp_path / "none.json")
    (tmp_path / "a.json").write_text('{"experiment_id": "E", "ceiling_usd": 0}', encoding="utf-8")
    with pytest.raises(BudgetError):
        LiveAuthorization.from_file(tmp_path / "a.json")


def test_no_live_client_without_grant_and_allow_live_is_gone(monkeypatch):
    created = []
    monkeypatch.setattr(adapter_mod.httpx, "Client", lambda *a, **k: created.append(1))
    with pytest.raises(LiveCallsDisabled):
        GeminiInteractionsClient()
    with pytest.raises(LiveCallsDisabled):
        GeminiInteractionsClient(live_grant=object())
    with pytest.raises(TypeError):
        GeminiInteractionsClient(allow_live=True)  # a boolean alone never authorises inference
    with pytest.raises(ExecutionBoundaryError):
        LiveGrant(authorization=None, dataset_sha256="x", models=frozenset(), max_attempts=1, budget=None)
    assert created == []  # refused before any HTTP client exists


# ===================================================================== 2. reservation and reconciliation
def test_worst_case_bound_uses_highest_period_prices_and_refuses_unbounded():
    flash = worst_case_cost_usd(FLASH, 10_000, 4096)
    assert flash == pytest.approx((10_000 * 1.50 + 4096 * 7.50) / 1e6)  # January 2027 prices even in December
    for args in [("gemini-9", 10, 10), (LITE, 0, 10), (LITE, 10, 0), (LITE, 10, None), (LITE, 300_000, 10),
                 (LITE, 10, 100_000), (LITE, 10.5, 10)]:
        with pytest.raises(BudgetError):
            worst_case_cost_usd(*args)
    assert input_upper_bound(system="é", user="a", schema_json="{}") == 2 + 1 + 3 * 2 + 2048


def test_missing_usage_retains_the_whole_reservation(tmp_path):
    dataset = _fixture_dataset()
    no_usage = httpx.MockTransport(lambda r: _ok(_expected(dataset)[_ref(r)], usage=None))
    partial = httpx.MockTransport(lambda r: _ok(_expected(dataset)[_ref(r)],
                                                usage={"total_input_tokens": 9000, "total_output_tokens": 800}))
    for i, transport in enumerate((no_usage, partial)):
        budget = _budget(tmp_path, name=f"l{i}.jsonl")
        call = run_benchmark(_config(), dataset, GeminiInteractionsClient(transport=transport, budget=budget))["records"][0]["calls"][0]
        assert call["budget_reconciled"] == [False] and call["cost_usd_estimated"] is None
        assert call["budget_charged_usd"] == call["budget_reserved_usd"] > 0
        assert budget.spent == pytest.approx(call["budget_reserved_usd"]) and "retain_uncertain" in _events(budget)
        budget.close()


def test_timeout_and_transport_failure_retain_reservations(tmp_path):
    dataset = _fixture_dataset()

    def timeout(request):
        raise httpx.ReadTimeout("slow", request=request)

    def broken(request):
        raise httpx.ConnectError("down", request=request)

    for i, handler in enumerate((timeout, broken, lambda r: httpx.Response(500), lambda r: httpx.Response(400))):
        budget = _budget(tmp_path, name=f"l{i}.jsonl")
        call = run_benchmark(_config(), dataset, GeminiInteractionsClient(transport=httpx.MockTransport(handler),
                                                                          budget=budget))["records"][0]["calls"][0]
        assert call["budget_charged_usd"] == call["budget_reserved_usd"] > 0 and call["budget_reconciled"] == [False]
        budget.close()


def test_reliable_usage_is_reconciled_at_billing_date_prices(tmp_path):
    dataset = _fixture_dataset()
    budget = _budget(tmp_path)
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: _ok(_expected(dataset)[_ref(r)])),
                                      budget=budget)
    call = run_benchmark(_config(), dataset, client)["records"][0]["calls"][0]
    usage = normalise_usage(USAGE)
    actual = usage_cost_usd(billing_prices(LITE, budget._today()), usage)
    assert call["budget_reconciled"] == [True] and call["budget_charged_usd"] == pytest.approx(actual, abs=1e-8)
    assert actual < call["budget_reserved_usd"] and budget.spent == pytest.approx(actual) and not budget.outstanding


def test_insufficient_remaining_budget_sends_no_request(tmp_path):
    dataset = _fixture_dataset()
    sent = []
    budget = _budget(tmp_path, ceiling=0.01)  # below one worst-case Flash-Lite reservation (~0.034 USD)
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: sent.append(1) or _ok({})), budget=budget)
    result = run_benchmark(_config(), dataset, client)
    assert sent == [] and result["stopped_on_budget"] and result["records"][0]["final_status"] == "not_run_budget"
    assert budget.spent == 0 and "refuse" in _events(budget)


def test_one_budget_is_shared_across_configurations_and_escalation(tmp_path):
    dataset = _fixture_dataset(EVAL2)
    expected = _expected(dataset)
    seen = []

    def handle(request):
        seen.append(json.loads(request.content)["model"])
        return _ok(expected[_ref(request)])

    lite = worst_case_cost_usd(LITE, 80_000, 4096)
    budget = _budget(tmp_path, ceiling=round(lite * 2.5, 6))  # room for about two worst-case attempts at a time
    client = GeminiInteractionsClient(transport=httpx.MockTransport(handle), budget=budget)
    results = run_experiment([_config("A"), _config("B", model=FLASH, level="low")], dataset, client, budget=budget)
    charged = sum(c["budget_charged_usd"] for r in results for rec in r["records"] for c in rec["calls"])
    assert budget.spent == pytest.approx(charged) and budget.spent <= budget.ceiling
    assert seen and set(seen) <= {LITE, FLASH}
    assert results[-1]["stopped_on_budget"] or len(results) == 2
    events = _events(budget)
    assert events.count("reserve") == events.count("reconcile_actual") + events.count("retain_uncertain")


def test_every_retry_attempt_is_reserved_and_settled(tmp_path):
    dataset = _fixture_dataset()
    expected = _expected(dataset)
    n = {"i": 0}

    def flaky(request):
        n["i"] += 1
        return httpx.Response(503) if n["i"] < 3 else _ok(expected[_ref(request)])

    budget = _budget(tmp_path)
    client = GeminiInteractionsClient(transport=httpx.MockTransport(flaky), sleep=lambda s: None, budget=budget)
    call = run_benchmark(_config(max_retries=2), dataset, client)["records"][0]["calls"][0]
    assert call["attempts"] == 3 and call["budget_reconciled"] == [False, False, True]
    per_attempt = worst_case_cost_usd(LITE, 1, 1)  # sanity: reservations are positive
    assert call["budget_reserved_usd"] > 3 * per_attempt
    events = _events(budget)
    assert events.count("reserve") == 3 and events.count("retain_uncertain") == 2 and events.count("reconcile_actual") == 1


def test_retry_refused_by_budget_stops_without_request(tmp_path):
    dataset = _fixture_dataset()
    sent = []
    budget = _budget(tmp_path, ceiling=round(worst_case_cost_usd(LITE, 80_000, 4096) * 1.5, 6))
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: sent.append(1) or httpx.Response(503)),
                                      sleep=lambda s: None, budget=budget)
    result = run_benchmark(_config(max_retries=3), dataset, client)
    assert len(sent) == 1 and result["stopped_on_budget"] and budget.spent <= budget.ceiling


def test_bound_violation_halts_the_budget(tmp_path):
    dataset = _fixture_dataset()
    huge = {"total_input_tokens": 9000, "total_output_tokens": 5000, "total_thought_tokens": 0}
    budget = _budget(tmp_path)
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: _ok(_expected(dataset)[_ref(r)], huge)),
                                      budget=budget)
    result = run_benchmark(_config(), dataset, client)
    assert budget.halted == "bound_assumption_failed" and result["stopped_on_budget"]
    with pytest.raises(BudgetError):
        budget.reserve(reservation_id="x", model=LITE, input_upper_tokens=10, max_output_tokens=10)


# ===================================================================== 3. persistence, audit, concurrency
def test_restart_cannot_reset_the_budget_and_crash_reservations_are_retained(tmp_path):
    budget = _budget(tmp_path, ceiling=1.0)
    amount = budget.reserve(reservation_id="r1", model=LITE, input_upper_tokens=10_000, max_output_tokens=4096)
    budget.close()  # simulated crash: reservation never settled
    again = _budget(tmp_path, ceiling=1.0)
    assert again.spent == pytest.approx(amount) and again.remaining == pytest.approx(1.0 - amount)
    assert again.session == 2 and _events(again)[-2:] == ["retain_uncertain", "resume"]
    again.close()
    with pytest.raises(BudgetError, match="ceiling differs"):
        _budget(tmp_path, ceiling=2.0)
    with pytest.raises(BudgetError, match="another experiment"):
        _budget(tmp_path, ceiling=1.0, eid="OTHER")


def test_ledger_tampering_and_concurrent_processes_are_refused(tmp_path):
    budget = _budget(tmp_path, ceiling=1.0)
    budget.reserve(reservation_id="r1", model=LITE, input_upper_tokens=10, max_output_tokens=10)
    with pytest.raises(BudgetError, match="locked"):
        _budget(tmp_path, ceiling=1.0)  # second process on the same ledger
    budget.settle(reservation_id="r1", model=LITE, http_status=None, status="timeout", usage=None)
    budget.close()
    original = budget.ledger_path.read_bytes()
    lines = original.decode("utf-8").splitlines()
    edited = [json.loads(x) for x in lines]
    settled = next(e for e in edited if e["event"] == "retain_uncertain")
    settled["charged_usd"] = 0.0  # an edit in the middle that would lower the spend
    budget.ledger_path.write_bytes(("\n".join(json.dumps(e, sort_keys=True) for e in edited) + "\n").encode("utf-8"))
    with pytest.raises(BudgetError, match="hash chain"):
        _budget(tmp_path, ceiling=1.0)
    removed = [x for x in lines if json.loads(x)["event"] != "reserve"]  # a deleted record breaks the chain too
    budget.ledger_path.write_bytes(("\n".join(removed) + "\n").encode("utf-8"))
    with pytest.raises(BudgetError, match="hash chain"):
        _budget(tmp_path, ceiling=1.0)
    # Documented limit: removing the LAST records (tail truncation) or the whole file is not detectable by the
    # application; a truncated reserve without its settle is still retained as spent at restart.
    budget.ledger_path.write_bytes(("\n".join(lines[:-1]) + "\n").encode("utf-8"))
    with _budget(tmp_path, ceiling=1.0) as again:
        assert again.spent > 0 and not again.outstanding


def test_ledger_is_content_free(tmp_path):
    dataset = _fixture_dataset()
    budget = _budget(tmp_path)
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: _ok(_expected(dataset)[_ref(r)])),
                                      budget=budget)
    run_benchmark(_config(), dataset, client)
    text = budget.ledger_path.read_text(encoding="utf-8")
    case = dataset.cases()[0]
    for fragment in (case["input"]["subject"], case["input"]["current_body"][:30], "fake-test-key", "devis"):
        assert fragment not in text
    allowed = {"experiment_id", "at", "prev_sha256", "sha256", "event", "ceiling_usd", "reservation_id", "model",
               "input_upper_tokens", "max_output_tokens", "amount_usd", "reserved_usd", "charged_usd", "usage",
               "exceeded_reservation", "output_bound_violated", "http_status", "status", "reason", "spent_usd",
               "remaining_usd", "halted"}
    assert all(set(json.loads(x)) <= allowed for x in text.splitlines())


def test_concurrent_reservations_never_exceed_the_ceiling(tmp_path):
    per = worst_case_cost_usd(LITE, 10_000, 4096)
    budget = _budget(tmp_path, ceiling=round(per * 5.5, 8))
    granted, barrier = [], threading.Barrier(20)

    def worker(i):
        barrier.wait()
        try:
            granted.append(budget.reserve(reservation_id=f"r{i}", model=LITE, input_upper_tokens=10_000,
                                          max_output_tokens=4096))
        except BudgetError:
            pass

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(granted) == 5 and sum(budget.outstanding.values()) <= budget.ceiling


# ===================================================================== 4. dataset execution boundary
def _registered(monkeypatch, tmp_path, dataset_path=SMOKE_CASE, kinds=("facts",)):
    """Simulate the PROPOSED reviewed registration (canonical registry file + REVIEWED_SCOPES) in-test."""
    digest = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    data = json.loads((ROOT / "benchmarks/synthetic_dataset_registry.json").read_text(encoding="utf-8"))
    data["datasets"] = [d for d in data["datasets"] if d["sha256"] != digest]  # idempotent if already registered
    data["datasets"].append({"sha256": digest, "file": "benchmarks/data/phase4_5_1/smoke_case.json",
                             "dataset_kinds": list(kinds), "entry_points": ["gemini_harness"],
                             "synthetic_basis": "test", "registered_on": "2026-12-01", "registered_in": "test",
                             "review_status": "test"})
    registry_file = tmp_path / "canonical_registry.json"
    registry_file.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(synthetic_boundary, "REGISTRY_PATH", registry_file)
    monkeypatch.setattr(synthetic_boundary, "REVIEWED_SCOPES",
                        synthetic_boundary.REVIEWED_SCOPES | {(digest, k, "gemini_harness") for k in kinds})
    return digest


def _mock_live_http(monkeypatch, dataset, handler=None):
    """Patch the adapter's httpx.Client so a live-mode client talks to a mock (no network)."""
    sent = []
    expected = _expected(dataset)
    real_client = httpx.Client
    respond = handler or (lambda r: _ok(expected[_ref(r)]))

    def fake_client(*a, **k):
        return real_client(transport=httpx.MockTransport(lambda r: sent.append(json.loads(r.content)["model"])
                                                         or respond(r)))

    monkeypatch.setattr(adapter_mod.httpx, "Client", fake_client)
    return sent


def _auth(digest, models=(LITE, FLASH), eid="LIVE-T", ceiling=0.25):
    return LiveAuthorization(eid, ceiling, "owner", "ticket-1", digest, tuple(models), "2099-12-31")


def _injected_registry(path):
    """Codex's reproduction: an unpinned in-memory registry with a non-fixture source string."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return SyntheticRegistry([RegisteredDataset(digest, frozenset({"facts"}), frozenset({"gemini_harness"}))],
                             "registry:in-test"), digest


def test_codex_registry_bypass_is_closed(tmp_path, monkeypatch):
    """Phase 4.5.1 reproduction: an injected registry used to obtain a live grant and send a request."""
    data = json.loads(SMOKE_CASE.read_text(encoding="utf-8"))
    data["dataset_id"] = "temporary-unregistered-probe"  # a temporary dataset, as in Codex's reproduction
    probe = tmp_path / "probe.json"
    probe.write_bytes(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    registry, digest = _injected_registry(probe)
    dataset = verify_dataset(probe, "facts", registry)  # still fine offline
    assert dataset.registry_source == "registry:in-test" and not dataset.from_test_fixture
    sent = _mock_live_http(monkeypatch, dataset)
    with ExperimentBudget("LIVE-T", 0.25, tmp_path / "l.jsonl", clock=lambda: "t") as budget:
        with pytest.raises(ExecutionBoundaryError, match="canonical"):
            authorise_live(_auth(digest), dataset, [_config()], budget, max_attempts=2)
        assert _events(budget) == ["open"]
    assert sent == []


def test_registration_is_rechecked_immediately_before_live_execution(tmp_path, monkeypatch):
    digest = _registered(monkeypatch, tmp_path)
    dataset = verify_dataset(SMOKE_CASE, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    sent = _mock_live_http(monkeypatch, dataset)
    budget = ExperimentBudget("LIVE-T", 0.25, tmp_path / "l.jsonl", clock=lambda: "t")
    grant = authorise_live(_auth(digest), dataset, [_config()], budget, max_attempts=2)
    client = GeminiInteractionsClient(live_grant=grant)
    # registration withdrawn after the grant: execution must refuse before any request
    monkeypatch.setattr(synthetic_boundary, "REVIEWED_SCOPES",
                        frozenset(x for x in synthetic_boundary.REVIEWED_SCOPES if x[0] != digest))
    with pytest.raises(ExecutionBoundaryError):
        run_benchmark(_config(), dataset, client)
    assert sent == [] and "reserve" not in _events(budget)
    budget.close()


def test_live_path_requires_verified_granted_dataset_and_reserves_every_attempt(tmp_path, monkeypatch):
    digest = _registered(monkeypatch, tmp_path)
    dataset = verify_dataset(SMOKE_CASE, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    sent = _mock_live_http(monkeypatch, dataset)
    budget = ExperimentBudget("LIVE-T", 0.25, tmp_path / "live.jsonl", clock=lambda: "t")
    grant = authorise_live(_auth(digest), dataset, [_config()], budget, max_attempts=2)
    client = GeminiInteractionsClient(live_grant=grant)
    assert client.live and client.budget is budget
    with pytest.raises(ExecutionBoundaryError):
        run_benchmark(_config(), dataset.cases(), client)  # arbitrary list: offline only
    with pytest.raises(ExecutionBoundaryError):
        run_benchmark(_config(), _fixture_dataset(EVAL2), client)  # fixture-registered, not canonical
    other = ExperimentBudget("X", 0.25, tmp_path / "other.jsonl")
    with pytest.raises(ExecutionBoundaryError):
        run_benchmark(_config(), dataset, client, budget=other)  # a caller cannot substitute a budget
    other.close()
    with pytest.raises(LiveCallsDisabled):
        GeminiInteractionsClient(live_grant=grant, budget=other)
    assert sent == []
    result = run_benchmark(_config(), dataset, client)
    assert sent == [LITE] and result["records"][0]["final_status"] == "valid"
    assert _events(budget).count("reserve") == 1 and result["dataset_sha256"] == dataset.sha256
    budget.close()


class _NoOpHook:
    """Codex's reproduction: a hook pointing at the granted budget whose methods do nothing."""

    def __init__(self, budget):
        self.budget = budget

    def before(self, attempt):
        pass

    def after(self, attempt, **kw):
        pass


def test_codex_noop_hook_bypass_is_closed(tmp_path, monkeypatch):
    digest = _registered(monkeypatch, tmp_path)
    dataset = verify_dataset(SMOKE_CASE, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    sent = _mock_live_http(monkeypatch, dataset, handler=lambda r: _ok({}))
    budget = ExperimentBudget("LIVE-T", 0.25, tmp_path / "l.jsonl", clock=lambda: "t")
    client = GeminiInteractionsClient(live_grant=authorise_live(_auth(digest), dataset, [_config()], budget,
                                                                max_attempts=2))
    kw = dict(request_id="x", model=LITE, system="S", user="U", schema={}, thinking_level="minimal",
              max_output_tokens=4096, timeout_seconds=1, max_retries=0, backoff_seconds=0)
    with pytest.raises(TypeError):
        client.call(**kw, budget_hook=_NoOpHook(budget))  # the hook parameter no longer exists
    with pytest.raises(AttributeError):
        client.budget = _NoOpHook(budget)  # budget is read-only, taken from the sealed grant
    assert sent == [] and _events(budget) == ["open"]
    call = client.call(**kw)  # the only path: internal, durable reservation first
    assert sent == [LITE] and _events(budget)[1:] == ["reserve", "reconcile_actual"]
    assert call.reserved_usd > 0 and call.reconciled == [True]
    budget.close()


def test_failed_durable_reservation_transmits_nothing(tmp_path, monkeypatch):
    digest = _registered(monkeypatch, tmp_path)
    dataset = verify_dataset(SMOKE_CASE, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    sent = _mock_live_http(monkeypatch, dataset)
    budget = ExperimentBudget("LIVE-T", 0.25, tmp_path / "l.jsonl", clock=lambda: "t")
    client = GeminiInteractionsClient(live_grant=authorise_live(_auth(digest), dataset, [_config()], budget,
                                                                max_attempts=2))

    def disk_full(event):
        raise OSError("disk full")

    monkeypatch.setattr(budget, "_write", disk_full)
    result = run_benchmark(_config(), dataset, client)
    assert sent == [] and result["records"][0]["final_status"] == "not_run_budget"
    budget.close()


def test_live_attempt_cap_is_enforced_by_the_client(tmp_path, monkeypatch):
    digest = _registered(monkeypatch, tmp_path)
    dataset = verify_dataset(SMOKE_CASE, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    sent = _mock_live_http(monkeypatch, dataset)
    budget = ExperimentBudget("LIVE-T", 1.0, tmp_path / "l.jsonl", clock=lambda: "t")
    auth = _auth(digest, ceiling=1.0)
    client = GeminiInteractionsClient(live_grant=authorise_live(auth, dataset, [_config()], budget, max_attempts=2))
    results = [run_benchmark(_config(eid), dataset, client) for eid in ("A", "B", "C")]
    assert len(sent) == 2 and client.requests_sent == 2
    assert results[2]["records"][0]["final_status"] == "not_run_attempt_limit"
    budget.close()


def test_authorise_live_refuses_fixture_mismatched_or_unallowed(tmp_path, monkeypatch):
    digest = _registered(monkeypatch, tmp_path)
    dataset = verify_dataset(SMOKE_CASE, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    budget = ExperimentBudget("LIVE-T", 0.25, tmp_path / "l.jsonl")
    auth = _auth(digest, models=(LITE,))
    with pytest.raises(ExecutionBoundaryError, match="Test-fixture"):
        authorise_live(auth, _fixture_dataset(), [_config()], budget, max_attempts=2)
    with pytest.raises(ExecutionBoundaryError, match="model"):
        authorise_live(auth, dataset, [_config(model=FLASH, level="low")], budget, max_attempts=2)
    with pytest.raises(ExecutionBoundaryError, match="model"):
        authorise_live(auth, dataset, [_config(escalation_model=FLASH, escalation_thinking_level="low",
                                               escalation_triggers=("invalid_output",))], budget, max_attempts=2)
    with pytest.raises(ExecutionBoundaryError, match="different dataset"):
        authorise_live(_auth("b" * 64, models=(LITE,)), dataset, [_config()], budget, max_attempts=2)
    for bad in (0, -1, None, True):
        with pytest.raises(ExecutionBoundaryError, match="attempts"):
            authorise_live(auth, dataset, [_config()], budget, max_attempts=bad)
    budget.close()
    wrong = ExperimentBudget("LIVE-T2", 0.25, tmp_path / "other.jsonl")
    with pytest.raises(ExecutionBoundaryError, match="Budget"):
        authorise_live(auth, dataset, [_config()], wrong, max_attempts=2)
    wrong.close()


def test_unregistered_datasets_are_refused_by_the_canonical_registry(tmp_path):
    budget = ExperimentBudget("LIVE-T", 0.25, tmp_path / "l.jsonl")
    data = json.loads(EVAL2.read_text(encoding="utf-8"))
    data["dataset_id"] = "temporary-unregistered-copy"
    probe = tmp_path / "eval2_copy.json"
    probe.write_bytes(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    for path in (probe,):
        registry, digest = _injected_registry(path)
        dataset = verify_dataset(path, "facts", registry)
        with pytest.raises(ExecutionBoundaryError, match="canonical"):
            authorise_live(_auth(digest), dataset, [_config()], budget, max_attempts=2)
    budget.close()


def test_verified_dataset_cannot_be_forged_or_mutated():
    with pytest.raises(ExecutionBoundaryError):
        VerifiedDataset("x.json", "a" * 64, "facts", "gemini_harness", "registry:x", None, ("X",), "b" * 64, "[]")
    dataset = _fixture_dataset()
    cases = dataset.cases()
    cases[0]["input"]["current_body"] = "tampered"
    assert dataset.cases()[0]["input"]["current_body"] != "tampered"
    object.__setattr__(dataset, "_cases_json", dataset._cases_json.replace("devis", "facture"))
    with pytest.raises(ExecutionBoundaryError):
        dataset.cases()


def test_new_datasets_are_not_registered_and_historical_scopes_are_unchanged():
    harness_scopes = {s for s in REVIEWED_SCOPES if s[2] == "gemini_harness"}
    eval2_digest = hashlib.sha256(EVAL2.read_bytes()).hexdigest()
    assert len(REVIEWED_SCOPES) == 8 and harness_scopes == {(smoke.SMOKE_SHA256, "facts", "gemini_harness"),
                                                            (eval2_digest, "facts", "gemini_harness")}
    registry = SyntheticRegistry.load()
    for path in (HELD,):
        with pytest.raises(UnregisteredDatasetError):
            verify_dataset(path, "facts", registry)
    registered = json.loads((ROOT / "benchmarks/synthetic_dataset_registry.json").read_text(encoding="utf-8"))
    digests = {hashlib.sha256(p.read_bytes()).hexdigest() for p in (HELD,)}
    assert not digests & {d["sha256"] for d in registered["datasets"]}


# ===================================================================== 5. EVAL2 dataset
EVAL2_DATA = json.loads(EVAL2.read_text(encoding="utf-8"))
EVAL2_CASES = EVAL2_DATA["cases"]
TEMPLATE = (VARIANTS_DIR / "user_template.txt").read_text(encoding="utf-8").rstrip("\n")


def test_eval2_metadata_allocation_and_status():
    assert EVAL2_DATA["review_status"] == "PENDING_CODEX_REVIEW" and "NOT REGISTERED" in EVAL2_DATA["registration"]
    assert len(EVAL2_CASES) == 40 and len({c["case_id"] for c in EVAL2_CASES}) == 40
    allocation = {a: sum(c["area"] == a for c in EVAL2_CASES) for a in EVAL2_DATA["allocation"]}
    assert allocation == EVAL2_DATA["allocation"] == {
        "devis": 10, "arret_de_valeur": 6, "accord_irrevocable": 6, "expertise": 4, "facture": 4,
        "reminder_ambiguous": 4, "informational": 3, "automatic_notification": 3}
    assert all(set(c["label_rationale_fr"]) == {"classification", "action", "facts", "review"} for c in EVAL2_CASES)
    assert (ROOT / EVAL2_DATA["labelling_guide"]).exists()


@pytest.mark.parametrize("case", EVAL2_CASES, ids=lambda c: c["case_id"])
def test_eval2_labels_satisfy_the_output_contract_and_pass_screening_unchanged(case):
    inp = {"message_ref": case["case_id"], **case["input"]}
    assert output_violations(case["case_id"], inp, case["expected_output"], SCHEMA, SUB_PARENT) == []
    user, screened, _ = gate(case["case_id"], case["input"], TEMPLATE)
    assert user is not None and screened["security_screen_status"] == "PASS"
    assert all(screened[k] == case["input"][k] for k in ("subject", "current_body", "quoted_history"))


def test_eval2_covers_the_required_scenarios():
    exp = [c["expected_output"] for c in EVAL2_CASES]
    scen = {s for c in EVAL2_CASES for s in c["scenarios"]}
    assert {e["business_action_required"] for e in exp} == {True, False, None}
    assert sum(e["urgency_facts"]["deadline_today_or_past"]["value"] is True or
               e["urgency_facts"]["vehicle_immobilised"]["value"] is True for e in exp) >= 3
    assert sum(e["attachment_mentioned_but_missing"]["value"] is True for e in exp) >= 2
    assert sum(e["urgency_facts"]["signal_only_in_quoted_history"] for e in exp) >= 2
    assert any(e["request_identifiers"]["superseded"] for e in exp)
    assert any("MULTIPLE_REQUESTS" in e["review_reasons"] for e in exp)
    assert any({"MISSING_CONTEXT", "AMBIGUOUS_REQUEST"} & set(e["review_reasons"]) for e in exp)
    assert {"filename_only", "misleading_subject", "amended_devis", "legitimate_automated", "quoted_history",
            "missing_attachment", "multiple_requests", "urgent", "non_urgent"} <= scen


def test_eval2_is_fictional_and_independent_of_prompt_and_frozen_material():
    text = EVAL2.read_text(encoding="utf-8") + HELD.read_text(encoding="utf-8") + SMOKE_CASE.read_text(encoding="utf-8")
    domains = set(re.findall(r"@([\w.-]+)", text))
    assert domains <= {"exemple.invalid"}
    redactor = pkg.Redactor(pkg.load_redaction_map())
    for path in (EVAL2, HELD, SMOKE_CASE):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert redactor.process(data, path.name) == data  # no confidential term
    studio = json.loads((ROOT / "workspace-studio/authoring/examples.json").read_text(encoding="utf-8"))["examples"]
    frozen = json.loads((ROOT / "benchmarks/data/synthetic_emails.json").read_text(encoding="utf-8"))["cases"]
    prior_bodies = {e["input"]["current_body"] for e in studio} | {c["email"]["body"] for c in frozen}
    prior_subjects = {e["input"]["subject"] for e in studio} | {c["email"]["subject"] for c in frozen}
    for c in EVAL2_CASES:
        assert c["input"]["current_body"] not in prior_bodies and c["input"]["subject"] not in prior_subjects
    case_text = json.dumps([c for p in (EVAL2, HELD, SMOKE_CASE) for c in json.loads(p.read_text(encoding="utf-8"))["cases"]],
                           ensure_ascii=False)
    assert "STUDIO-EX" not in case_text and "TEST-0" not in case_text  # provenance may name them; cases never do


def test_security_held_cases_are_separate_and_never_reach_the_provider(tmp_path):
    held = json.loads(HELD.read_text(encoding="utf-8"))["cases"]
    assert held and not {c["case_id"] for c in held} & {c["case_id"] for c in EVAL2_CASES}
    for c in held:
        user, _, rules = gate(c["case_id"], c["input"], TEMPLATE)
        assert user is None and rules, c["case_id"]


def test_stage4_escalation_simulation_uses_runtime_signals_only(tmp_path):
    from mailflow_benchmark.gemini.harness import simulate_escalation
    dataset = _fixture_dataset(EVAL2)
    expected = _expected(dataset)

    def lite(request):
        ref = _ref(request)
        return _ok({}) if ref == "EVAL2-01" else _ok(expected[ref])  # one invalid output from the primary

    a = run_benchmark(_config("A"), dataset, GeminiInteractionsClient(transport=httpx.MockTransport(lite)))
    b = run_benchmark(_config("B", model=FLASH, level="low"), dataset,
                      GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: _ok(expected[_ref(r)]))))
    sim = simulate_escalation(a, b, ("invalid_output", "contract_violation"))
    by_id = {r["case_id"]: r for r in sim["records"]}
    assert by_id["EVAL2-01"]["final_status"] == "valid" and len(by_id["EVAL2-01"]["calls"]) == 2
    assert sim["escalated_records"] == 1  # labels requiring review elsewhere do not trigger these signals
    review_sim = simulate_escalation(a, b, ("missing_context",))
    flagged = {c for c, e in expected.items() if "MISSING_CONTEXT" in e["review_reasons"]}
    assert review_sim["escalated_records"] == len(flagged)  # here the primary echoed the labels, so they coincide


# ===================================================================== 6. smoke test (mocked)
def test_smoke_plan_is_two_requests_without_retries_and_within_ceiling():
    plan, configs = smoke.load_plan()
    assert [c.model for c in configs] == [LITE, FLASH] and plan["reservation_ceiling_usd"] == 0.25
    assert plan["request_policy"]["store"] is False and plan["request_policy"]["automatic_retries"] == 0
    assert smoke.request_policy_violations(configs) == []
    dataset = _fixture_dataset()
    case = dataset.cases()[0]
    system = (VARIANTS_DIR / "compact.system.md").read_text(encoding="utf-8")
    schema = (VARIANTS_DIR / "output_schema.gemini.json").read_text(encoding="utf-8")
    user, _, _ = gate(case["case_id"], case["input"], TEMPLATE)
    worst = sum(worst_case_cost_usd(c.model, input_upper_bound(system=system, user=user, schema_json=schema), 4096)
                for c in configs)
    assert worst <= 0.25  # both requests fit at once, even before reconciliation


def test_mocked_smoke_passes_every_check(tmp_path):
    report = smoke.mock_run(tmp_path)
    assert report["all_passed"] and report["requests_sent"] == 2 and not report["request_policy_violations"]
    assert all(all(o["checks"].values()) for o in report["outcomes"])
    assert report["budget"]["charged_usd"] <= 0.25


def _timeout(request):
    raise httpx.ReadTimeout("slow", request=request)


def _transport_error(request):
    raise httpx.ConnectError("down", request=request)


def _response_kinds(expected):
    body = lambda payload: httpx.Response(200, json=payload)  # noqa: E731
    broken = dict(expected, requires_review=False, review_reasons=[])  # breaks the local contract
    return {
        "http_400_schema_rejected": lambda r: httpx.Response(400),
        "http_500": lambda r: httpx.Response(500),
        "http_429": lambda r: httpx.Response(429),
        "timeout": _timeout,
        "transport_error": _transport_error,
        "invalid_json": lambda r: httpx.Response(200, json={
            "status": "completed", "usage": USAGE,
            "steps": [{"type": "model_output", "content": [{"type": "text", "text": "{not json"}]}]}),
        "local_contract_failure": lambda r: _ok(broken),
        "missing_usage": lambda r: _ok(expected, usage=None),
        "partial_usage": lambda r: _ok(expected, usage={"total_input_tokens": 9000, "total_output_tokens": 800}),
        "invalid_usage": lambda r: _ok(expected, usage={"total_input_tokens": "9000", "total_output_tokens": 800,
                                                        "total_thought_tokens": 1}),
        "unexpected_structure_steps": lambda r: body({"status": "completed", "usage": USAGE, "steps": "oops"}),
        "unexpected_structure_list": lambda r: body([1, 2, 3]),
        "model_failed": lambda r: body({"status": "failed", "usage": USAGE}),
        "truncated": lambda r: body({"status": "incomplete", "usage": USAGE}),
    }


SMOKE_EXPECTED = _expected(_fixture_dataset())["SMOKE-01"]


@pytest.mark.parametrize("kind", sorted(_response_kinds(SMOKE_EXPECTED)))
def test_smoke_stops_after_any_failed_first_check(tmp_path, kind):
    _, configs = smoke.load_plan()
    dataset = _fixture_dataset()
    respond = _response_kinds(SMOKE_EXPECTED)[kind]
    sent = []
    with ExperimentBudget("S", 0.25, tmp_path / "l.jsonl", mode="new") as budget:
        client = GeminiInteractionsClient(transport=httpx.MockTransport(
            lambda r: sent.append(json.loads(r.content)["model"]) or respond(r)), budget=budget, sleep=lambda s: None)
        report = smoke.run_smoke(client, dataset, configs)
    assert sent == [LITE] and report["requests_sent"] == 1  # no retry, no second model
    assert report["stopped"].startswith("S1-LITE failed") and not report["all_passed"]
    assert len(report["outcomes"]) == 1 and not report["outcomes"][0]["passed"]


def test_smoke_stops_on_budget_failure_before_any_request(tmp_path):
    _, configs = smoke.load_plan()
    dataset = _fixture_dataset()
    sent = []
    with ExperimentBudget("S", 0.01, tmp_path / "l.jsonl", mode="new") as budget:
        client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: sent.append(1) or _ok({})),
                                          budget=budget)
        report = smoke.run_smoke(client, dataset, configs)
    assert sent == [] and report["requests_sent"] == 0 and report["stopped"].startswith("S1-LITE failed")


def test_smoke_second_request_failure_is_reported(tmp_path):
    _, configs = smoke.load_plan()
    dataset = _fixture_dataset()
    with ExperimentBudget("S", 0.25, tmp_path / "l.jsonl", mode="new") as budget:
        client = GeminiInteractionsClient(transport=httpx.MockTransport(
            lambda r: _ok(SMOKE_EXPECTED) if json.loads(r.content)["model"] == LITE else httpx.Response(400)),
            budget=budget)
        report = smoke.run_smoke(client, dataset, configs)
    assert report["requests_sent"] == 2 and report["stopped"].startswith("S1-FLASH failed")
    assert report["outcomes"][0]["passed"] and not report["all_passed"]


def test_smoke_reservation_matches_the_reviewed_figure():
    case = _fixture_dataset().cases()[0]
    _, configs = smoke.load_plan()
    parts = smoke.worst_case_plan_usd(case, configs)
    assert [round(x, 7) for x in parts] == [0.0337894, 0.148467] and round(sum(parts), 7) == 0.1822564


# ===================================================================== 7. constrained live smoke entry point
def _live_smoke_env(tmp_path, monkeypatch, *, register=True, handler=None, auth_overrides=None):
    if register:
        _registered(monkeypatch, tmp_path)
    monkeypatch.setattr(smoke, "forbidden_ledger_roots", lambda: [])  # pytest's tmp_path lives in a temp dir
    # The two-request mode is fail-closed on the pending confidentiality decision; these tests exercise its
    # remaining safeguards as if that decision had been recorded (see test_free_tier_one_request.py).
    monkeypatch.setattr(smoke, "COMPACT_PAYLOAD_OWNER_APPROVED", True)
    sent = _mock_live_http(monkeypatch, _fixture_dataset(), handler)
    auth = {"experiment_id": "P45-STAGE1-SMOKE", "ceiling_usd": 0.25, "authorised_by": "owner",
            "authorisation_reference": "ticket-smoke", "dataset_sha256": smoke.SMOKE_SHA256,
            "allowed_models": [LITE, FLASH], "valid_until": "2099-12-31", **(auth_overrides or {})}
    auth_path = tmp_path / "auth" / "smoke_authorisation.json"
    auth_path.parent.mkdir()
    auth_path.write_text(json.dumps(auth), encoding="utf-8")
    ledger = tmp_path / "durable" / "smoke_ledger.jsonl"
    return auth_path, ledger, sent


def test_live_smoke_is_refused_without_the_reviewed_registration(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_smoke_env(tmp_path, monkeypatch, register=False)
    monkeypatch.setattr(synthetic_boundary, "REVIEWED_SCOPES", frozenset(
        s for s in synthetic_boundary.REVIEWED_SCOPES if s[0] != smoke.SMOKE_SHA256))
    with pytest.raises(synthetic_boundary.RegistryError):
        smoke.run_live_smoke(auth_path, ledger, smoke.CONFIRMATION)
    assert sent == [] and not ledger.exists() and not auth_path.with_name(auth_path.name + ".consumed").exists()


def test_live_smoke_success_path_sends_two_requests_and_consumes_the_authorisation(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_smoke_env(tmp_path, monkeypatch)
    report = smoke.run_live_smoke(auth_path, ledger, smoke.CONFIRMATION)
    assert report["all_passed"] and report["requests_sent"] == 2 and sent == [LITE, FLASH]
    assert report["mode"] == "live" and report["budget"]["ceiling_usd"] == 0.25
    summary = inspect_ledger(ledger)
    assert summary["event_counts"]["reserve"] == 2 and summary["unsettled_reservations_usd"] == 0
    assert (ledger.parent / "SMOKE_LIVE_REPORT.json").exists()
    assert auth_path.with_name(auth_path.name + ".consumed").exists()
    with pytest.raises(smoke.SmokeRefused, match="Ledger or lock already exists"):
        smoke.run_live_smoke(auth_path, ledger, smoke.CONFIRMATION)  # never resume
    with pytest.raises(smoke.SmokeRefused, match="already used"):
        smoke.run_live_smoke(auth_path, tmp_path / "durable2" / "l.jsonl", smoke.CONFIRMATION)  # never restart
    assert len(sent) == 2


@pytest.mark.parametrize("kind", ["http_400_schema_rejected", "invalid_json", "missing_usage", "transport_error"])
def test_live_smoke_failure_path_stops_after_one_request(tmp_path, monkeypatch, kind):
    respond = _response_kinds(SMOKE_EXPECTED)[kind]
    auth_path, ledger, sent = _live_smoke_env(tmp_path, monkeypatch, handler=respond)
    report = smoke.run_live_smoke(auth_path, ledger, smoke.CONFIRMATION)
    assert sent == [LITE] and report["requests_sent"] == 1 and not report["all_passed"]
    assert inspect_ledger(ledger)["unsettled_reservations_usd"] == 0


@pytest.mark.parametrize("change", [
    {"confirmation": "yes"},
    {"auth": {"ceiling_usd": 0.3}},
    {"auth": {"ceiling_usd": 0.2}},
    {"auth": {"allowed_models": [LITE]}},
    {"auth": {"allowed_models": [LITE, FLASH, "gemini-3.6-flash"]}},
    {"auth": {"dataset_sha256": "a" * 64}},
    {"auth": {"experiment_id": "OTHER"}},
    {"relative_ledger": True},
    {"no_key": True},
    {"configs": True},
])
def test_live_smoke_preflight_refusals_create_nothing(tmp_path, monkeypatch, change):
    auth_path, ledger, sent = _live_smoke_env(tmp_path, monkeypatch, auth_overrides=change.get("auth"))
    if change.get("no_key"):
        monkeypatch.delenv("GEMINI_API_KEY")
    if change.get("configs"):
        monkeypatch.setattr(smoke, "PINNED_CONFIGS", [dict(c, max_output_tokens=8192) for c in smoke.PINNED_CONFIGS])
    target = Path("relative_ledger.jsonl") if change.get("relative_ledger") else ledger
    with pytest.raises(smoke.SmokeRefused):
        smoke.run_live_smoke(auth_path, target, change.get("confirmation", smoke.CONFIRMATION))
    assert sent == [] and not ledger.exists() and not auth_path.with_name(auth_path.name + ".consumed").exists()


def test_live_smoke_refuses_a_temporary_ledger_location(tmp_path, monkeypatch):
    auth_path, _, sent = _live_smoke_env(tmp_path, monkeypatch)
    monkeypatch.setattr(smoke, "forbidden_ledger_roots", lambda: [tmp_path.resolve()])
    with pytest.raises(smoke.SmokeRefused, match="temporary"):
        smoke.run_live_smoke(auth_path, tmp_path / "durable" / "l.jsonl", smoke.CONFIRMATION)
    assert sent == []


def test_real_temp_directories_are_forbidden_for_ledgers():
    assert Path(tempfile.gettempdir()).resolve() in smoke.forbidden_ledger_roots()


def test_ledger_modes_never_recreate_or_resume_silently(tmp_path):
    with pytest.raises(BudgetError, match="missing"):
        ExperimentBudget("E", 0.25, tmp_path / "none.jsonl", mode="resume")
    with ExperimentBudget("E", 0.25, tmp_path / "l.jsonl", mode="new"):
        pass
    with pytest.raises(BudgetError, match="already exists"):
        ExperimentBudget("E", 0.25, tmp_path / "l.jsonl", mode="new")
    summary = inspect_ledger(tmp_path / "l.jsonl")
    assert summary["records"] == 1 and summary["experiment_id"] == "E"
    with pytest.raises(BudgetError, match="missing"):
        inspect_ledger(tmp_path / "gone.jsonl")
    (tmp_path / "bad.jsonl").write_text('{"event": "open"}\n', encoding="utf-8")
    with pytest.raises(BudgetError):
        inspect_ledger(tmp_path / "bad.jsonl")
