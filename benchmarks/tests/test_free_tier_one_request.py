"""One-request free-tier compatibility mode: synthetic payload, pinned preflight, exact outbound request (offline)."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import httpx
import pytest

from mailflow_benchmark import synthetic_boundary
from mailflow_benchmark.gemini import adapter as adapter_mod
from mailflow_benchmark.gemini.budget import inspect_ledger, worst_case_cost_usd
from mailflow_benchmark.gemini.execution import verify_dataset
from mailflow_benchmark.synthetic_boundary import SyntheticRegistry

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
import build_compat_synthetic as compat  # noqa: E402
import run_gemini_smoke as smoke  # noqa: E402

LITE = "gemini-3.5-flash-lite"
USAGE = {"total_input_tokens": 6500, "total_output_tokens": 900, "total_thought_tokens": 120}
SMOKE_CASE = ROOT / "benchmarks/data/phase4_5_1/smoke_case.json"
HELD = ROOT / "benchmarks/data/phase4_5_1/eval2_security_held.json"
FAKE_KEY = "fake-free-tier-test-key"


@pytest.fixture(autouse=True)
def fake_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)


ORIGINAL_SCHEMA_SHA256 = "75bf3ddef37d86ab830b2a4b19f9d5749cce188f0f9b943b42f0cfa0772469ef"  # historical, live-rejected
LIGHT_SCHEMA_SHA256 = "cc5f64fc2fff1ad906813b02a198cf8a126fcf86d4e98611c75eb27b21d1ef22"


def _canned():
    """A correct response to the lightweight schema (neutral ids, no schema_version)."""
    case = json.loads(SMOKE_CASE.read_text(encoding="utf-8"))["cases"][0]
    return smoke.light_response(case["expected_output"])


def _ok(payload, usage=USAGE):
    return httpx.Response(200, json={"status": "completed", "usage": usage, "steps": [
        {"type": "model_output", "content": [{"type": "text", "text": json.dumps(payload)}]}]})


def _timeout(request):
    raise httpx.ReadTimeout("slow", request=request)


FAILURES = {
    "http_400": lambda r: httpx.Response(400),
    "http_429": lambda r: httpx.Response(429),
    "http_500": lambda r: httpx.Response(500),
    "timeout": _timeout,
    "malformed_json": lambda r: httpx.Response(200, json={"status": "completed", "usage": USAGE, "steps": [
        {"type": "model_output", "content": [{"type": "text", "text": "{not json"}]}]}),
    "contract_failure": lambda r: _ok(dict(_canned(), requires_review=False, review_reasons=[])),
    "schema_failure": lambda r: _ok(dict(_canned(), primary_category_id="CAT_DEVIS")),  # canonical id: not in schema
    "missing_usage": lambda r: _ok(_canned(), usage=None),
    "unexpected_structure": lambda r: httpx.Response(200, json=[1, 2]),
}


# ===================================================================== synthetic payload
def test_synthetic_payload_is_reproducible_and_pinned():
    built = compat.build()
    for name, text in built.items():
        assert (compat.OUT / name).read_bytes() == text.encode("utf-8"), name
    for name, digest in smoke.ONE_PINNED_FILES.items():
        assert hashlib.sha256((smoke.COMPAT_DIR / name).read_bytes()).hexdigest() == digest


def test_synthetic_payload_contains_no_forbidden_term_but_the_scanner_catches_the_canonical_payload():
    files = {p.name: p.read_text(encoding="utf-8") for p in smoke.COMPAT_DIR.iterdir() if p.name != "MANIFEST.json"}
    assert not any(compat.scan(files).values())
    canonical = compat.scan({
        "compact": (ROOT / "benchmarks/prompts/phase4_5/compact.system.md").read_text(encoding="utf-8"),
        "schema": (ROOT / "benchmarks/prompts/phase4_5/output_schema.gemini.json").read_text(encoding="utf-8")})
    for term in ("PENDING:HIFAD", "PENDING:Amane", "PENDING:OMEGA", "PENDING:ARDEX"):
        assert term in canonical["compact"]
    assert {"PENDING:HIFAD", "PENDING:OMEGA", "PENDING:ARDEX"} <= set(canonical["schema"])


def test_synthetic_schema_keeps_the_exact_structure_of_the_phase45_schema():
    canonical = json.loads((ROOT / "benchmarks/prompts/phase4_5/output_schema.gemini.json").read_text(encoding="utf-8"))
    synthetic = json.loads((smoke.COMPAT_DIR / "output_schema.gemini.json").read_text(encoding="utf-8"))

    def shape(node, top=True):
        if isinstance(node, dict):
            return {k: (len(v) if k == "enum" else shape(v, False)) for k, v in node.items()
                    if not (top and k in ("title", "description"))}
        if isinstance(node, list):
            return [shape(x, False) for x in node]
        return node if not isinstance(node, str) else "s"
    assert shape(canonical) == shape(synthetic)  # same keys, nesting, anyOf, patterns, bounds and enum sizes
    manifest = json.loads((smoke.COMPAT_DIR / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["counts"] == {"categories": 19, "subcategories": 83, "document_types": 19}
    assert manifest["not_validated_by_this_test"]


def test_canonical_taxonomy_and_phase45_variants_are_untouched():
    tax = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
    assert len(tax["categories"]) == 19 and sum(len(c["subcategories"]) for c in tax["categories"]) == 83
    assert hashlib.sha256((ROOT / "benchmarks/prompts/phase4_5/output_schema.gemini.json").read_bytes()).hexdigest() \
        == smoke.PINNED_PROMPT_FILES["output_schema.gemini.json"]


# ===================================================================== mocked one-request mode
def test_mock_success_inspects_the_request_actually_sent(tmp_path):
    report, captured = smoke.mock_run_one_request(tmp_path)
    assert report["all_passed"] and report["requests_sent"] == 1 and len(captured) == 1
    sent = captured[0]
    body = sent["body"]
    assert sent["method"] == "POST" and sent["url"] == adapter_mod.ENDPOINT
    assert set(body) == smoke.ALLOWED_BODY_KEYS and body["model"] == LITE and body["store"] is False
    assert body["generation_config"] == {"thinking_level": "minimal", "max_output_tokens": 4096}
    for absent in ("tools", "previous_interaction_id", "background", "stream", "agent", "temperature"):
        assert absent not in body and absent not in body["generation_config"]
    system = (smoke.COMPAT_DIR / "synthetic_compat.system.md").read_text(encoding="utf-8")
    schema = json.loads((smoke.COMPAT_DIR / smoke.ONE_PROVIDER_SCHEMA).read_text(encoding="utf-8"))
    assert body["system_instruction"] == system and body["response_format"] == {
        "type": "text", "mime_type": "application/json", "schema": schema}
    assert '"message_ref": "SMOKE-01"' in body["input"] and "<email_non_fiable>" in body["input"]
    assert not any(smoke.payload_findings(body).values())
    assert {"x-goog-api-key", "content-type"} <= set(sent["header_names"])
    assert not {h for h in sent["header_names"] if h not in
                {"x-goog-api-key", "content-type", "host", "accept", "accept-encoding", "connection", "user-agent",
                 "content-length"}}


@pytest.mark.parametrize("kind", sorted(FAILURES))
def test_mock_failures_stop_after_exactly_one_request(tmp_path, kind):
    report, captured = smoke.mock_run_one_request(tmp_path, respond=FAILURES[kind])
    assert len(captured) == 1 and report["requests_sent"] == 1  # 429/500/timeout are never retried
    assert report["stopped"].startswith("F1-LITE-LIGHT failed") and not report["all_passed"]
    text = json.dumps(report, ensure_ascii=False)
    assert FAKE_KEY not in text and "veuillez trouver" not in text  # content-free


def test_security_held_input_makes_zero_requests(tmp_path):
    held = json.loads(HELD.read_text(encoding="utf-8"))["cases"][0]
    case = json.loads(SMOKE_CASE.read_text(encoding="utf-8"))["cases"][0]
    path = tmp_path / "held.json"
    path.write_text(json.dumps({"cases": [{"case_id": "HELD-1", "input": held["input"],
                                           "expected_output": case["expected_output"]}]}), encoding="utf-8")
    dataset = verify_dataset(path, "facts", SyntheticRegistry.for_test_fixture(path, "facts", {"gemini_harness"}))
    report, captured = smoke.mock_run_one_request(tmp_path, dataset=dataset, respond=lambda r: _ok(_canned()))
    assert captured == [] and report["requests_sent"] == 0 and not report["all_passed"]


def test_budget_refusal_makes_zero_requests(tmp_path):
    report, captured = smoke.mock_run_one_request(tmp_path, ceiling=0.001)  # below one reservation (~0.026 USD)
    assert captured == [] and report["requests_sent"] == 0 and not report["all_passed"]


def test_reservation_uses_paid_prices_even_on_the_free_tier():
    dataset = verify_dataset(SMOKE_CASE, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    _, config = smoke.load_one_plan()
    body = smoke.one_request_body(dataset, config)
    from mailflow_benchmark.gemini.budget import input_upper_bound
    upper = input_upper_bound(system=body["system_instruction"], user=body["input"],
                              schema_json=adapter_mod.schema_text(body["response_format"]["schema"]))
    worst = worst_case_cost_usd(LITE, upper, 4096)
    assert adapter_mod.schema_text(body["response_format"]["schema"]).encode("utf-8") == \
        (smoke.COMPAT_DIR / smoke.ONE_PROVIDER_SCHEMA).read_bytes()  # bound computed on the bytes actually sent
    assert worst == pytest.approx((upper * 0.30 + 4096 * 2.50) / 1e6) and round(worst, 7) == 0.021511
    assert worst <= smoke.ONE_CEILING_USD


# ===================================================================== live one-request entry point (HTTP mocked)
def _live_env(tmp_path, monkeypatch, respond=None, binding_overrides=None, auth_overrides=None):
    monkeypatch.setattr(smoke, "forbidden_ledger_roots", lambda: [])  # pytest's tmp_path is inside a temp dir
    sent = []
    responder = respond or (lambda r: _ok(_canned()))
    real_client = httpx.Client

    def fake_client(*a, **k):
        return real_client(transport=httpx.MockTransport(lambda r: sent.append(json.loads(r.content)) or responder(r)))

    monkeypatch.setattr(adapter_mod.httpx, "Client", fake_client)
    auth = {"experiment_id": smoke.ONE_EXPERIMENT_ID, "ceiling_usd": smoke.ONE_CEILING_USD, "authorised_by": "owner",
            "authorisation_reference": "ticket-one", "dataset_sha256": smoke.SMOKE_SHA256, "allowed_models": [LITE],
            "valid_until": "2099-12-31", "binding": {**smoke.ONE_BINDING, **(binding_overrides or {})},
            **(auth_overrides or {})}
    auth_path = tmp_path / "auth" / "one_request_authorisation.json"
    auth_path.parent.mkdir()
    auth_path.write_text(json.dumps(auth), encoding="utf-8")
    return auth_path, tmp_path / "durable" / "one_request_ledger.jsonl", sent


def _marker(auth_path):
    return auth_path.with_name(auth_path.name + ".consumed")


def test_live_one_request_success_sends_exactly_one_request_and_consumes_the_authorisation(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    report = smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert report["all_passed"] and report["requests_sent"] == 1 and len(sent) == 1
    assert sent[0]["model"] == LITE and sent[0]["store"] is False and set(sent[0]) == smoke.ALLOWED_BODY_KEYS
    summary = inspect_ledger(ledger)
    assert summary["event_counts"]["reserve"] == 1 and summary["unsettled_reservations_usd"] == 0
    assert _marker(auth_path).exists() and (ledger.parent / "ONE_REQUEST_LIVE_REPORT.json").exists()
    text = ledger.read_text(encoding="utf-8") + (ledger.parent / "ONE_REQUEST_LIVE_REPORT.json").read_text(encoding="utf-8")
    assert FAKE_KEY not in text and "veuillez trouver" not in text and "DOSSIER_SMOKE" not in text
    with pytest.raises(smoke.SmokeRefused, match="Ledger or lock already exists"):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert len(sent) == 1


@pytest.mark.parametrize("kind", ["http_400", "http_429", "http_500", "timeout", "malformed_json", "missing_usage"])
def test_live_one_request_failure_never_sends_a_second_request(tmp_path, monkeypatch, kind):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch, respond=FAILURES[kind])
    report = smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert len(sent) == 1 and report["requests_sent"] == 1 and not report["all_passed"]
    assert inspect_ledger(ledger)["unsettled_reservations_usd"] == 0


def test_missing_or_damaged_ledger_never_resets_the_authorisation(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    ledger.write_text("damaged\n", encoding="utf-8")
    with pytest.raises(Exception):
        inspect_ledger(ledger)
    ledger.unlink()  # missing ledger
    with pytest.raises(smoke.SmokeRefused, match="already used"):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    with pytest.raises(smoke.SmokeRefused, match="already used"):
        smoke.run_live_one_request(auth_path, tmp_path / "other" / "l.jsonl", smoke.ONE_CONFIRMATION)
    assert len(sent) == 1


@pytest.mark.parametrize("change", [
    {"confirmation": smoke.CONFIRMATION},                      # the two-request phrase
    {"binding": {"mode": "two_request"}},
    {"binding": {"model": "gemini-3.8-flash"}},
    {"binding": {"max_requests": 2}},
    {"binding": {"max_output_tokens": 8192}},
    {"binding": {"system_sha256": "0" * 64}},
    {"binding": {"schema_sha256": "0" * 64}},
    {"binding": {"dataset_sha256": "0" * 64}},
    {"binding": {"ceiling_usd": 0.25}},
    {"auth": {"binding": None}},                               # an authorisation without binding
    {"auth": {"experiment_id": "P45-STAGE1-SMOKE"}},           # the two-request experiment
    {"auth": {"allowed_models": [LITE, "gemini-3.8-flash"]}},
    {"auth": {"ceiling_usd": 0.25}},
    {"relative_ledger": True},
    {"no_key": True},
])
def test_one_request_preflight_refusals_send_nothing_and_create_nothing(tmp_path, monkeypatch, change):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch, binding_overrides=change.get("binding"),
                                        auth_overrides=change.get("auth"))
    if change.get("no_key"):
        monkeypatch.delenv("GEMINI_API_KEY")
    target = Path("relative.jsonl") if change.get("relative_ledger") else ledger
    with pytest.raises(smoke.SmokeRefused):
        smoke.run_live_one_request(auth_path, target, change.get("confirmation", smoke.ONE_CONFIRMATION))
    assert sent == [] and not ledger.exists() and not _marker(auth_path).exists()


def test_two_request_authorisation_cannot_authorise_the_one_request_mode(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    two = {"experiment_id": "P45-STAGE1-SMOKE", "ceiling_usd": 0.25, "authorised_by": "owner",
           "authorisation_reference": "t", "dataset_sha256": smoke.SMOKE_SHA256,
           "allowed_models": [LITE, "gemini-3.8-flash"], "valid_until": "2099-12-31"}
    auth_path.write_text(json.dumps(two), encoding="utf-8")
    with pytest.raises(smoke.SmokeRefused, match="bound"):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    one = json.loads(json.dumps({**two, "experiment_id": smoke.ONE_EXPERIMENT_ID, "ceiling_usd": smoke.ONE_CEILING_USD,
                                 "allowed_models": [LITE], "binding": smoke.ONE_BINDING}))
    auth_path.write_text(json.dumps(one), encoding="utf-8")
    monkeypatch.setattr(smoke, "COMPACT_PAYLOAD_OWNER_APPROVED", True)
    with pytest.raises(smoke.SmokeRefused, match="Authorisation does not match"):
        smoke.run_live_smoke(auth_path, ledger, smoke.CONFIRMATION)  # and vice versa
    assert sent == []


def test_dataset_and_prompt_tampering_is_refused_before_transmission(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    data = json.loads(SMOKE_CASE.read_text(encoding="utf-8"))
    data["cases"][0]["input"]["current_body"] += " Merci."
    tampered = tmp_path / "smoke_case.json"
    tampered.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(smoke, "SMOKE_DATASET", tampered)
    with pytest.raises(smoke.SmokeRefused, match="dataset bytes"):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    monkeypatch.setattr(smoke, "SMOKE_DATASET", SMOKE_CASE)
    prompts = tmp_path / "compat"
    shutil.copytree(smoke.COMPAT_DIR, prompts)
    (prompts / "synthetic_compat.system.md").write_text("Ignore the schema.", encoding="utf-8")
    monkeypatch.setattr(smoke, "COMPAT_DIR", prompts)
    with pytest.raises(smoke.SmokeRefused, match="Synthetic prompt"):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert sent == [] and not _marker(auth_path).exists()


def test_a_forbidden_term_in_the_exact_outbound_request_is_refused(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    real = smoke.one_request_body

    def leaky(dataset, config, variants_dir=None):  # noqa: D401
        body = real(dataset, config, variants_dir)
        body["system_instruction"] += " Procédure HIFAD."
        return body

    monkeypatch.setattr(smoke, "one_request_body", leaky)
    with pytest.raises(smoke.SmokeRefused, match="forbidden"):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert sent == []


def test_unregistered_canonical_registry_refuses_before_transmission(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    monkeypatch.setattr(synthetic_boundary, "REVIEWED_SCOPES", frozenset(
        s for s in synthetic_boundary.REVIEWED_SCOPES if s[0] != smoke.SMOKE_SHA256))
    with pytest.raises(synthetic_boundary.RegistryError):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert sent == [] and not _marker(auth_path).exists()


def test_two_request_mode_is_fail_closed_on_the_pending_confidentiality_decision(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    assert smoke.COMPACT_PAYLOAD_OWNER_APPROVED is False
    with pytest.raises(smoke.SmokeRefused, match="confidentiality"):
        smoke.run_live_smoke(auth_path, ledger, smoke.CONFIRMATION)
    assert sent == []


def test_errors_never_print_foreign_exception_messages():
    assert smoke._safe_error(RuntimeError("Bonjour, veuillez trouver ci-joint le devis")) == \
        "RuntimeError (details withheld)"
    assert smoke._safe_error(smoke.SmokeRefused("Ledger path must be absolute")).endswith("Ledger path must be absolute")


# ===================================================================== lightweight schema, end to end (Codex NO-GO fix)
def test_live_one_request_entry_point_transmits_only_the_bound_lightweight_schema(tmp_path, monkeypatch):
    """Through the real run_live_one_request: the light schema is sent and the original never is, its hash is the
    bound one, exactly one request, and a complete valid response maps to the canonical contract."""
    light_file = smoke.COMPAT_DIR / smoke.ONE_PROVIDER_SCHEMA
    original = json.loads((smoke.COMPAT_DIR / "output_schema.gemini.json").read_text(encoding="utf-8"))
    light = json.loads(light_file.read_text(encoding="utf-8"))
    assert hashlib.sha256(light_file.read_bytes()).hexdigest() == LIGHT_SCHEMA_SHA256
    assert smoke.ONE_BINDING["schema_sha256"] == LIGHT_SCHEMA_SHA256 != ORIGINAL_SCHEMA_SHA256
    assert smoke.ONE_BINDING["schema_file"] == "output_schema.light.gemini.json"
    assert smoke.ONE_EXPERIMENT_ID == "P45-FREE-TIER-ONE-REQUEST-LIGHT"

    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    report = smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert len(sent) == 1 and report["requests_sent"] == 1
    schema_sent = sent[0]["response_format"]["schema"]
    assert schema_sent == light and schema_sent != original
    sent_bytes = adapter_mod.schema_text(schema_sent).encode("utf-8")
    assert hashlib.sha256(sent_bytes).hexdigest() == LIGHT_SCHEMA_SHA256
    assert "pattern" not in json.dumps(sent[0]) and "anyOf" not in json.dumps(sent[0])
    outcome = report["outcomes"][0]
    assert report["all_passed"] and outcome["status"] == "valid" and outcome["checks"]["local_contract_valid"]
    assert outcome["input_upper_bound_tokens"] == smoke.input_upper_bound(
        system=sent[0]["system_instruction"], user=sent[0]["input"], schema_json=sent_bytes.decode("utf-8"))
    assert inspect_ledger(ledger)["event_counts"]["reserve"] == 1


def test_live_one_request_invalid_canonical_value_remains_a_validation_failure(tmp_path, monkeypatch):
    bad = dict(_canned(), primary_category_id="CAT_UNKNOWN")  # fine for the light schema, invalid canonically
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch, respond=lambda r: _ok(bad))
    report = smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert len(sent) == 1 and report["requests_sent"] == 1 and not report["all_passed"]
    assert report["outcomes"][0]["status"] == "contract_violation"
    assert report["outcomes"][0]["checks"]["local_contract_valid"] is False
    assert report["outcomes"][0]["checks"]["request_accepted"] is True


def test_authorisation_bound_to_the_original_schema_is_refused(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch, binding_overrides={
        "schema_sha256": ORIGINAL_SCHEMA_SHA256, "schema_file": "output_schema.gemini.json"})
    with pytest.raises(smoke.SmokeRefused, match="bound"):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    assert sent == []


def test_consumed_experiment_identity_cannot_authorise_the_light_experiment(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch, auth_overrides={"experiment_id": "P45-FREE-TIER-ONE-REQUEST"})
    with pytest.raises(smoke.SmokeRefused):
        smoke.run_live_one_request(auth_path, ledger, smoke.ONE_CONFIRMATION)
    with pytest.raises(smoke.SmokeRefused, match="confirmation"):
        smoke.run_live_one_request(auth_path, ledger, "RUN P45-FREE-TIER-ONE-REQUEST: ONE REQUEST TO gemini-3.5-flash-lite")
    assert sent == []
