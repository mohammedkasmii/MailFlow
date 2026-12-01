"""Lightweight provider schema (after the live 'too many states' HTTP 400), provider error reporting, parsing."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import httpx
import pytest

from mailflow_benchmark.gemini.adapter import GeminiInteractionsClient, provider_error, sanitize_provider_text
from mailflow_benchmark.gemini.config import ExperimentConfig
from mailflow_benchmark.gemini.harness import LIGHT_SCHEMA_FILE, load_contract, run_benchmark
from mailflow_benchmark.output_contract import output_violations, provider_to_canonical, validate

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
import build_compat_synthetic as compat  # noqa: E402
import run_gemini_smoke as smoke  # noqa: E402

COMPAT = ROOT / "benchmarks/prompts/compat_synthetic"
LIGHT = json.loads((COMPAT / LIGHT_SCHEMA_FILE).read_text(encoding="utf-8"))
FULL = json.loads((COMPAT / "contract_schema.json").read_text(encoding="utf-8"))
SUB_PARENT = json.loads((COMPAT / "sub_parent.json").read_text(encoding="utf-8"))
FAKE_KEY = "fake-light-schema-key"
GOOGLE_400 = {"error": {"code": "invalid_request", "message": (
    "The specified schema produces a constraint that has too many states for serving. Typical causes of this error "
    "are schemas with lots of text (for example, very long property or enum names), schemas with long array length "
    "limits (especially when nested), or schemas using complex value matchers.")}}


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)


def _smoke_response():
    case = json.loads((ROOT / "benchmarks/data/phase4_5_1/smoke_case.json").read_text(encoding="utf-8"))["cases"][0]
    full = smoke.synthetic_expected(case["expected_output"])
    return {k: v for k, v in full.items() if k != "schema_version"}  # what a light-schema response looks like


def _walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def _tree(schema):
    """Field names, nesting and required lists (the information the light schema must preserve)."""
    if not isinstance(schema, dict):
        return None
    out = {"required": sorted(schema.get("required", []))}
    if "properties" in schema:
        out["properties"] = {k: _tree(v) for k, v in schema["properties"].items() if k != "schema_version"}
    if "items" in schema:
        out["items"] = _tree(schema["items"])
    out["required"] = [r for r in out["required"] if r != "schema_version"]
    return out


# ===================================================================== light schema
def test_light_schema_drops_every_grammar_heavy_keyword():
    for node in _walk(LIGHT):
        assert not set(node) & {"enum", "const", "pattern", "minLength", "maxLength", "minItems", "maxItems",
                                "anyOf", "$schema", "$id"}, node
    assert "schema_version" not in LIGHT["properties"] and "schema_version" not in LIGHT["required"]
    after = compat.complexity(LIGHT)
    assert {k: after[k] for k in ("enum_values", "pattern", "anyOf", "length_bounds", "item_bounds")} == \
        dict.fromkeys(("enum_values", "pattern", "anyOf", "length_bounds", "item_bounds"), 0)


def test_light_schema_preserves_every_business_field_type_and_required_list():
    assert _tree(LIGHT) == _tree(FULL)  # same 55 fields, nesting and required lists (minus schema_version)
    assert LIGHT["properties"]["business_action_required"]["type"] == ["boolean", "null"]
    assert LIGHT["properties"]["urgency_facts"]["properties"]["deadline_text"]["type"] == ["string", "null"]
    assert LIGHT["properties"]["primary_category_id"]["type"] == "string"
    assert "REQUEST_VALIDATION" in LIGHT["properties"]["intent_ids"]["items"]["description"]


def test_reviewed_schema_is_kept_unchanged_and_light_schema_is_clean_and_reproducible():
    assert hashlib.sha256((COMPAT / "output_schema.gemini.json").read_bytes()).hexdigest() == \
        "75bf3ddef37d86ab830b2a4b19f9d5749cce188f0f9b943b42f0cfa0772469ef"  # historical, kept unchanged
    assert (COMPAT / LIGHT_SCHEMA_FILE).read_bytes() == compat.build()[LIGHT_SCHEMA_FILE].encode("utf-8")
    assert not any(compat.scan({"light": (COMPAT / LIGHT_SCHEMA_FILE).read_text(encoding="utf-8")}).values())


# ===================================================================== mapping and local validation
def test_light_response_maps_to_the_canonical_contract_and_validates_strictly():
    light = _smoke_response()
    assert validate(light, LIGHT) == []
    canonical = provider_to_canonical(light, "synthetic-compat/0.1.0")
    inp = {"message_ref": "SMOKE-01", **json.loads((ROOT / "benchmarks/data/phase4_5_1/smoke_case.json")
                                                   .read_text(encoding="utf-8"))["cases"][0]["input"]}
    assert output_violations("T", inp, canonical, FULL, SUB_PARENT) == []


@pytest.mark.parametrize("breakage", [
    lambda r: r.update(primary_category_id="CAT_UNKNOWN"),           # enum now enforced only locally
    lambda r: r.update(intent_ids=["NOT_AN_INTENT"]),
    lambda r: r["evidence"][0].update(evidence_id="X1"),               # pattern now enforced only locally
    lambda r: r.update(email_summary_fr="x" * 401),                    # length now enforced only locally
    lambda r: r.update(category_ids=["CAT_S01"] * 5),                  # item count now enforced only locally
    lambda r: r.pop("urgency_facts"),                                  # required field missing
    lambda r: r.update(schema_version="other/1"),                     # a model-sent version is kept, then rejected
])
def test_constraints_removed_from_the_provider_schema_still_fail_locally(breakage):
    light = _smoke_response()
    breakage(light)
    canonical = provider_to_canonical(light, "synthetic-compat/0.1.0")
    inp = {"message_ref": "SMOKE-01", **json.loads((ROOT / "benchmarks/data/phase4_5_1/smoke_case.json")
                                                   .read_text(encoding="utf-8"))["cases"][0]["input"]}
    assert output_violations("T", inp, canonical, FULL, SUB_PARENT)


def test_non_object_response_is_not_repaired():
    assert provider_to_canonical(["x"], "v") == ["x"] and provider_to_canonical(None, "v") is None


def _harness(handler, tmp_path):
    from mailflow_benchmark.gemini.execution import verify_dataset
    from mailflow_benchmark.synthetic_boundary import SyntheticRegistry
    path = ROOT / "benchmarks/data/phase4_5_1/smoke_case.json"
    dataset = verify_dataset(path, "facts", SyntheticRegistry.for_test_fixture(path, "facts", {"gemini_harness"}))
    config = ExperimentConfig(experiment_id="L", model="gemini-3.5-flash-lite", prompt_variant="synthetic_compat",
                              thinking_level="minimal", max_retries=0, backoff_seconds=0.0)
    sent = []
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: sent.append(json.loads(r.content))
                                                                    or handler(r)))
    result = run_benchmark(config, dataset, client, variants_dir=COMPAT, contract=load_contract(COMPAT),
                           provider_schema_file=LIGHT_SCHEMA_FILE)
    return result, sent


def _ok(payload):
    return httpx.Response(200, json={"status": "completed", "steps": [
        {"type": "model_output", "content": [{"type": "text", "text": json.dumps(payload)}]}],
        "usage": {"total_input_tokens": 21, "total_output_tokens": 45, "total_thought_tokens": 0}})


def test_harness_sends_the_light_schema_and_validates_the_mapped_response(tmp_path):
    result, sent = _harness(lambda r: _ok(_smoke_response()), tmp_path)
    assert len(sent) == 1 and sent[0]["response_format"]["schema"] == LIGHT
    record = result["records"][0]
    assert record["final_status"] == "valid" and record["final_output"]["schema_version"] == "synthetic-compat/0.1.0"
    bad = dict(_smoke_response(), primary_category_id="CAT_UNKNOWN")
    record = _harness(lambda r: _ok(bad), tmp_path)[0]["records"][0]
    assert record["final_status"] == "contract_violation" and record["violations"]


# ===================================================================== provider error reporting
def test_google_400_code_and_message_are_reported_sanitised(tmp_path):
    result, _ = _harness(lambda r: httpx.Response(400, json=GOOGLE_400), tmp_path)
    call = result["records"][0]["calls"][0]
    assert call["http_status"] == 400 and call["provider_error_code"] == "invalid_request"
    assert call["provider_error_message"].startswith("The specified schema produces a constraint that has too many")
    assert len(call["provider_error_message"]) <= 300


def test_provider_text_is_redacted_and_bounded():
    key_like = "AI" + "za" + "SyA1234567890" + "abcdefghijklmnopqrstu"  # fabricated; built at run time, no literal
    message = (f"Bad key {FAKE_KEY} and {key_like}; "
               "authorization: Bearer abc.def x-goog-api-key=zzz contact garage@example.com "
               "input was \"Bonjour, veuillez trouver ci-joint le devis de réparation du véhicule\"\n\t" + "y" * 500)
    code, text = provider_error({"error": {"status": "INVALID_ARGUMENT", "message": message}}, (FAKE_KEY,))
    assert code == "INVALID_ARGUMENT" and len(text) <= 300
    for leaked in (FAKE_KEY, "AIzaSy", "abc.def", "zzz", "garage@example.com", "veuillez trouver", "\n", "\t"):
        assert leaked not in text
    assert provider_error("not json", ()) == (None, None) and provider_error({"error": {}}, ()) == (None, None)
    assert sanitize_provider_text(None) is None


def test_non_json_error_body_and_no_raw_body_stored():
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: httpx.Response(500, text="<html>")))
    call = client.call(request_id="r", model="gemini-3.5-flash-lite", system="S", user="U", schema={},
                       thinking_level="minimal", max_output_tokens=10, timeout_seconds=1, max_retries=0,
                       backoff_seconds=0)
    assert call.http_status == 500 and call.provider_error_code is None and call.provider_error_message is None
    assert "<html>" not in repr(call)


# ===================================================================== parsing of the observed live structure
def test_observed_successful_interaction_structure_is_parsed():
    observed = {"id": "v1_x", "status": "completed",
                "steps": [{"type": "model_output", "content": [{"type": "text", "text": "{\"a\": 1}"}]}],
                "usage": {"total_input_tokens": 21, "total_output_tokens": 45, "total_thought_tokens": 0,
                          "total_tokens": 66}}
    client = GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=observed)))
    call = client.call(request_id="r", model="gemini-3.5-flash-lite", system="S", user="U", schema={},
                       thinking_level="minimal", max_output_tokens=4096, timeout_seconds=1, max_retries=0,
                       backoff_seconds=0)
    assert call.status == "completed_json" and call.parsed == {"a": 1}
    assert call.usage["input_tokens"] == 21 and call.usage["output_tokens"] == 45 and call.usage["thought_tokens"] == 0
    assert set(call.usage["_reported"]) == {"input_tokens", "output_tokens", "thought_tokens"}


def test_retry_after_a_provider_error_resends_the_identical_request():
    bodies, n = [], {"i": 0}

    def handle(request):
        bodies.append(request.content)
        n["i"] += 1
        return httpx.Response(429, json=GOOGLE_400) if n["i"] == 1 else httpx.Response(200, json={"status": "completed"})

    client = GeminiInteractionsClient(transport=httpx.MockTransport(handle), sleep=lambda s: None)
    client.call(request_id="r", model="gemini-3.5-flash-lite", system="S", user="U", schema={"type": "object"},
                thinking_level="minimal", max_output_tokens=10, timeout_seconds=1, max_retries=1, backoff_seconds=0)
    assert len(bodies) == 2 and bodies[0] == bodies[1] and json.loads(bodies[1])["model"] == "gemini-3.5-flash-lite"
