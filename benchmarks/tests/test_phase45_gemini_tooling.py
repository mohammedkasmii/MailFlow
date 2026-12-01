"""Phase 4.5 preparation: offline tests for the Gemini adapter, harness, metrics, variants and cost simulation.

Mocked transport only; fictional data only; no API key is hardcoded (a fake value is set in the test
environment and must never appear in results).
"""
import json
import re
import sys
from pathlib import Path

import httpx
import pytest

from mailflow_benchmark.gemini import adapter as adapter_mod
from mailflow_benchmark.gemini.adapter import GeminiInteractionsClient, LiveCallsDisabled
from mailflow_benchmark.gemini.config import ExperimentConfig
from mailflow_benchmark.gemini.harness import load_cases, run_benchmark
from mailflow_benchmark.gemini.metrics import compute
from mailflow_benchmark.gemini.pricing import call_cost_usd, price_on
from mailflow_benchmark.synthetic_boundary import SyntheticRegistry, UnregisteredDatasetError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "benchmarks" / "tools"))
import build_prompt_variants as variants_builder  # noqa: E402
import build_studio_package as pkg  # noqa: E402
import validate_studio_package as validator  # noqa: E402
import simulate_gemini_costs as costs  # noqa: E402

FAKE_KEY = "fake-test-key-not-a-secret"
EXAMPLES = json.loads((ROOT / "workspace-studio/authoring/examples.json").read_text(encoding="utf-8"))["examples"]
EXPECTED = {e["example_id"]: e["expected_output"] for e in EXAMPLES}


@pytest.fixture(autouse=True)
def fake_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)


def _response(body: dict, status="completed", usage=None, text=None):
    return httpx.Response(200, json={
        "id": "v1_fake", "status": status,
        "steps": [{"type": "model_output", "content": [{"type": "text", "text": text if text is not None else json.dumps(body)}]}],
        "usage": usage or {"total_input_tokens": 10000, "total_output_tokens": 600, "total_thought_tokens": 100,
                           "total_cached_tokens": 0, "total_tokens": 10700}})


def _ref_from(request: httpx.Request) -> str:
    body = json.loads(request.content)
    payload = re.search(r"<email_non_fiable>\n(.*)\n</email_non_fiable>", body["input"], re.S).group(1)
    return json.loads(payload)["message_ref"]


def _facts_dataset(tmp_path, ids=None):
    path = tmp_path / "facts.json"
    chosen = [e for e in EXAMPLES if ids is None or e["example_id"] in ids]
    path.write_text(json.dumps({"provenance": "fictional Studio examples (test fixture)", "examples": chosen},
                               ensure_ascii=False), encoding="utf-8")
    registry = SyntheticRegistry.for_test_fixture(path, "facts", entry_points={"gemini_harness"})
    return path, registry


def _config(**kw):
    base = dict(experiment_id="T", model="gemini-3.5-flash-lite", prompt_variant="compact", thinking_level="minimal",
                max_retries=2, backoff_seconds=0.01)
    base.update(kw)
    return ExperimentConfig(**base)


# --- adapter -----------------------------------------------------------------------------------------
def test_no_network_without_mock_or_explicit_authorisation():
    with pytest.raises(LiveCallsDisabled):
        GeminiInteractionsClient()


def test_api_key_comes_from_environment_only(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    source = (ROOT / "benchmarks/src/mailflow_benchmark/gemini/adapter.py").read_text(encoding="utf-8")
    assert not re.search(r"AIza[0-9A-Za-z_-]{10,}", source)


def test_request_shape_store_false_schema_thinking_and_no_temperature():
    seen = []

    def handle(request):
        seen.append(request)
        return _response(EXPECTED["STUDIO-EX-01"])

    client = GeminiInteractionsClient(transport=httpx.MockTransport(handle))
    call = client.call(request_id="r1", model="gemini-3.5-flash-lite", system="S", user="U", schema={"type": "object"},
                       thinking_level="minimal", max_output_tokens=4096, timeout_seconds=5, max_retries=0, backoff_seconds=0)
    body = json.loads(seen[0].content)
    assert seen[0].url == httpx.URL(adapter_mod.ENDPOINT) and seen[0].headers["x-goog-api-key"] == FAKE_KEY
    assert body["store"] is False and body["response_format"]["mime_type"] == "application/json"
    assert body["generation_config"] == {"thinking_level": "minimal", "max_output_tokens": 4096}
    assert "temperature" not in json.dumps(body)
    assert call.status == "completed_json" and call.parsed["message_ref"] == "STUDIO-EX-01"
    assert FAKE_KEY not in repr(call)


def test_bounded_retries_on_transient_errors_only():
    sleeps, counter = [], {"n": 0}

    def flaky(request):
        counter["n"] += 1
        return httpx.Response(503) if counter["n"] == 1 else _response(EXPECTED["STUDIO-EX-02"])

    client = GeminiInteractionsClient(transport=httpx.MockTransport(flaky), sleep=sleeps.append)
    call = client.call(request_id="r", model="gemini-3.5-flash-lite", system="S", user="U", schema={}, thinking_level="minimal",
                       max_output_tokens=10, timeout_seconds=5, max_retries=2, backoff_seconds=1.5)
    assert call.status == "completed_json" and call.attempts == 2 and sleeps == [1.5]
    bad = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: httpx.Response(400)), sleep=sleeps.append)
    assert bad.call(request_id="r", model="m", system="S", user="U", schema={}, thinking_level="minimal", max_output_tokens=1,
                    timeout_seconds=5, max_retries=2, backoff_seconds=1).attempts == 1
    limited = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: httpx.Response(429)), sleep=lambda s: None)
    result = limited.call(request_id="r", model="m", system="S", user="U", schema={}, thinking_level="minimal",
                          max_output_tokens=1, timeout_seconds=5, max_retries=2, backoff_seconds=1)
    assert result.attempts == 3 and result.status == "http_error" and result.http_status == 429


def test_timeouts_truncation_and_invalid_json_are_classified():
    def timeout(request):
        raise httpx.ReadTimeout("slow", request=request)

    t = GeminiInteractionsClient(transport=httpx.MockTransport(timeout), sleep=lambda s: None)
    assert t.call(request_id="r", model="m", system="S", user="U", schema={}, thinking_level="minimal", max_output_tokens=1,
                  timeout_seconds=1, max_retries=1, backoff_seconds=0).status == "timeout"
    trunc = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: _response({}, status="incomplete")))
    assert trunc.call(request_id="r", model="m", system="S", user="U", schema={}, thinking_level="minimal",
                      max_output_tokens=1, timeout_seconds=1, max_retries=0, backoff_seconds=0).status == "truncated"
    invalid = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: _response({}, text="not json")))
    assert invalid.call(request_id="r", model="m", system="S", user="U", schema={}, thinking_level="minimal",
                        max_output_tokens=1, timeout_seconds=1, max_retries=0, backoff_seconds=0).status == "invalid_json"


def test_cost_uses_dated_prices_and_bills_thinking_as_output():
    assert price_on("gemini-3.8-flash", "2026-12-15").input == 0.75 and price_on("gemini-3.8-flash", "2027-01-01").input == 1.50
    cost = call_cost_usd("gemini-3.5-flash-lite", "2027-01-01", input_tokens=10000, output_tokens=600,
                         thought_tokens=100, cached_tokens=4000)
    assert cost == pytest.approx((6000 * 0.30 + 4000 * 0.03 + 700 * 2.50) / 1e6)


# --- configuration -----------------------------------------------------------------------------------
@pytest.mark.parametrize("kw", [dict(model="gemini-2.5-flash"), dict(model="gemini-3.8-flash", thinking_level="minimal"),
                                dict(prompt_variant="huge"), dict(max_retries=9),
                                dict(escalation_model="gemini-3.5-flash-lite", escalation_thinking_level="minimal",
                                     escalation_triggers=("invalid_output",)),
                                dict(escalation_triggers=("invalid_output",))])
def test_invalid_configurations_are_rejected(kw):
    with pytest.raises(ValueError):
        _config(**kw)


def test_config_hash_is_reproducible():
    assert _config().config_hash() == _config().config_hash() != _config(repeats=2).config_hash()


def test_shipped_experiment_configs_are_valid():
    # Phase 4.5.1: spending moved from per-config caps to one shared ExperimentBudget; the 240-call proposal
    # is superseded by the staged plan (stage files below).
    folder = ROOT / "benchmarks/prompts/phase4_5/experiments"
    smoke = ExperimentConfig.from_file(folder / "stage1_smoke.json")
    paired = ExperimentConfig.from_file(folder / "stage2_paired.json")
    assert [c.experiment_id for c in smoke] == ["S1-LITE", "S1-FLASH"] and {c.experiment_id for c in paired} == {"A", "B"}
    assert "SUPERSEDED" in json.loads((folder / "first_live_experiment.json").read_text(encoding="utf-8"))["status"]
    assert not hasattr(smoke[0], "max_spend_usd")


# --- harness end to end (mocked) ----------------------------------------------------------------------
def test_unregistered_dataset_is_refused_before_any_request(tmp_path):
    path, _ = _facts_dataset(tmp_path)
    with pytest.raises(UnregisteredDatasetError):
        load_cases(path, "facts")  # default registry: no scope for gemini_harness


def test_harness_screens_validates_and_scores_with_mocked_transport(tmp_path):
    path, registry = _facts_dataset(tmp_path)
    cases = load_cases(path, "facts", registry)
    refs = []

    def handle(request):
        ref = _ref_from(request)
        refs.append(ref)
        return _response(EXPECTED[ref])

    client = GeminiInteractionsClient(transport=httpx.MockTransport(handle))
    result = run_benchmark(_config(), cases, client)
    metrics = compute(result, cases)
    held = [r["case_id"] for r in result["records"] if r["final_status"] == "held_by_screen"]
    assert held == ["STUDIO-EX-15"] and "STUDIO-EX-15" not in refs  # authentication-only mail never sent
    assert metrics["status_counts"]["valid"] == len(cases) - 1
    assert metrics["structured_output_validity"] == 1.0 and metrics["evidence_validity_rate"] == 1.0
    assert metrics["categories"]["micro"]["precision"] == 1.0
    assert len({r["request_id"] for r in result["records"]}) == len(cases)
    assert metrics["estimated_cost_usd"] > 0 and FAKE_KEY not in json.dumps(result)


def test_contract_violations_in_model_output_are_detected(tmp_path):
    path, registry = _facts_dataset(tmp_path, {"STUDIO-EX-01"})
    cases = load_cases(path, "facts", registry)
    broken = dict(EXPECTED["STUDIO-EX-01"], requires_review=False, review_reasons=[])
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: _response(broken)))
    record = run_benchmark(_config(), cases, client)["records"][0]
    assert record["final_status"] == "contract_violation"
    assert any("ATTACHMENT_CONTENT_NEEDED" in v for v in record["violations"])


def test_selective_escalation_calls_flash_once(tmp_path):
    path, registry = _facts_dataset(tmp_path, {"STUDIO-EX-02"})
    cases = load_cases(path, "facts", registry)

    def handle(request):
        model = json.loads(request.content)["model"]
        return _response({}, text="{broken") if model == "gemini-3.5-flash-lite" else _response(EXPECTED[_ref_from(request)])

    config = _config(escalation_model="gemini-3.8-flash", escalation_thinking_level="low",
                     escalation_triggers=("invalid_output", "contract_violation"))
    record = run_benchmark(config, cases, GeminiInteractionsClient(transport=httpx.MockTransport(handle)))["records"][0]
    assert [c["model"] for c in record["calls"]] == ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
    assert record["final_status"] == "valid" and record["calls"][1]["escalated"]


def test_spend_cap_stops_further_calls(tmp_path):
    # Phase 4.5.1: the cap is a shared ExperimentBudget reserved BEFORE each attempt (see test_phase451_*).
    from mailflow_benchmark.gemini.budget import ExperimentBudget, worst_case_cost_usd
    path, registry = _facts_dataset(tmp_path, {"STUDIO-EX-01", "STUDIO-EX-02", "STUDIO-EX-03"})
    cases = load_cases(path, "facts", registry)
    sent = []
    ceiling = round(worst_case_cost_usd("gemini-3.5-flash-lite", 80_000, 4096) * 0.5, 6)  # below one reservation
    with ExperimentBudget("T", ceiling, tmp_path / "ledger.jsonl") as budget:
        client = GeminiInteractionsClient(transport=httpx.MockTransport(
            lambda r: sent.append(1) or _response(EXPECTED[_ref_from(r)])), budget=budget)
        result = run_benchmark(_config(), cases, client)
    assert result["stopped_on_budget"] and budget.spent == 0 and sent == []
    assert [r["final_status"] for r in result["records"]] == ["not_run_budget"] * 3


# --- prompt variants -----------------------------------------------------------------------------------
def test_variants_are_reproducible_and_clean():
    built = variants_builder.build(pkg.Sources())
    for name, text in built.items():
        assert (ROOT / "benchmarks/prompts/phase4_5" / name).read_bytes() == text.encode("utf-8"), name
    ctx = validator.confidentiality_context()
    for name in ("minimal.system.md", "compact.system.md", "complete.system.md", "MANIFEST.json"):
        assert validator.confidentiality_findings(built[name], ctx) == [], name
    for name in ("minimal.system.md", "compact.system.md", "complete.system.md"):
        guidance = re.sub(r"```text\n.*?```", "", built[name], flags=re.S)  # fenced e-mail text is data
        assert not pkg.PRIORITY_LEVEL.search(guidance), name
        assert not re.search(r"\bTEST-\d{3}\b", built[name])


def test_variants_keep_canonical_ids_and_gemini_schema_subset():
    built = variants_builder.build(pkg.Sources())
    tax = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
    cats = [c["id"] for c in tax["categories"]]
    subs = [s["id"] for c in tax["categories"] for s in c["subcategories"]]
    assert all(f"`{c}`" in built["minimal.system.md"] for c in cats)
    assert all(f"`{i}`" in built["compact.system.md"] for i in cats + subs)
    schema_text = built["output_schema.gemini.json"]
    assert '"$schema"' not in schema_text and '"const"' not in schema_text
    assert not re.search(r'"type": \[', schema_text)
    manifest = json.loads(built["MANIFEST.json"])
    assert manifest["compact_examples"] and all(x.startswith("STUDIO-EX-") for x in manifest["compact_examples"])
    sizes = {k: v["system_estimated_tokens"] for k, v in manifest["variants"].items()}
    assert sizes["minimal"] < sizes["compact"] < sizes["complete"]


# --- cost simulation -------------------------------------------------------------------------------------
def test_cost_simulation_is_deterministic_and_ordered():
    a, b = costs.simulate("2027-01-01"), costs.simulate("2027-01-01")
    assert a == b

    def monthly(mode, variant="compact", cache="none", vol=100):
        return next(r["usd_per_month"] for r in a["triage_rows"]
                    if (r["mode"], r["variant"], r["cache"], r["emails_per_day"]) == (mode, variant, cache, vol))

    assert monthly("flash_lite_only") < monthly("flash_lite_with_escalation") < monthly("flash_only")
    assert monthly("flash_lite_only", "minimal") < monthly("flash_lite_only") < monthly("flash_lite_only", "complete")
    assert "ESTIMATE" in a["status"]
