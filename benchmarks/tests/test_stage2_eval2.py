"""Stage 2 EVAL2 accuracy run: sanitised prompt, rewritten dataset, pinned 40-case runner, stop policy (offline)."""
from __future__ import annotations

import difflib
import hashlib
import json
import sys
from pathlib import Path

import httpx
import pytest

from mailflow_benchmark import synthetic_boundary
from mailflow_benchmark.gemini import adapter as adapter_mod
from mailflow_benchmark.gemini.budget import inspect_ledger

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
import build_eval2_sanitized_prompt as sanitized  # noqa: E402
import run_gemini_eval2 as eval2  # noqa: E402

LITE = "gemini-3.5-flash-lite"
ORIGINAL_COMPACT_SHA256 = "66e0537799c3dfd881eb53d76c7738452ff4cb00327ffbedb24a8e0c90902ec4"
DATA = json.loads(eval2.DATASET.read_text(encoding="utf-8"))
CASES = {c["case_id"]: c for c in DATA["cases"]}
STUDIO = {e["example_id"]: e for e in json.loads(
    (ROOT / "workspace-studio/authoring/examples.json").read_text(encoding="utf-8"))["examples"]}
COMPACT_EXAMPLES = ("STUDIO-EX-01", "STUDIO-EX-02", "STUDIO-EX-07", "STUDIO-EX-09", "STUDIO-EX-14", "STUDIO-EX-17")
USAGE = {"total_input_tokens": 8200, "total_output_tokens": 900, "total_thought_tokens": 0}


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-stage2-key")


def _ref(request):
    return json.loads(json.loads(request.content)["input"].split("<email_non_fiable>\n")[1]
                      .split("\n</email_non_fiable>")[0])["message_ref"]


def _ok(payload):
    return httpx.Response(200, json={"status": "completed", "usage": USAGE, "steps": [
        {"type": "model_output", "content": [{"type": "text", "text": json.dumps(payload)}]}]})


def _correct(request):
    return _ok(eval2.sanitized_light_response(CASES[_ref(request)]["expected_output"]))


# ===================================================================== sanitised prompt (D1)
def test_sanitized_prompt_is_reproducible_and_the_original_is_unchanged():
    assert hashlib.sha256((ROOT / sanitized.SRC_SYSTEM).read_bytes()).hexdigest() == ORIGINAL_COMPACT_SHA256
    for name, text in sanitized.build().items():
        assert (sanitized.OUT / name).read_bytes() == text.encode("utf-8"), name
    for name, digest in eval2.PINNED_FILES.items():
        assert hashlib.sha256((eval2.PROMPT_DIR / name).read_bytes()).hexdigest() == digest


def test_sanitized_prompt_removes_pending_terms_but_keeps_the_taxonomy():
    original = (ROOT / sanitized.SRC_SYSTEM).read_text(encoding="utf-8")
    text = (eval2.PROMPT_DIR / eval2.SYSTEM_FILE).read_text(encoding="utf-8")
    assert sanitized.scan({"p": text})["p"] == []
    assert {"PENDING:HIFAD", "PENDING:Amane", "PENDING:OMEGA", "PENDING:ARDEX"} <= set(sanitized.scan({"o": original})["o"])
    changed = [a for a, b in zip(original.splitlines(), text.splitlines()) if a != b]
    assert len(original.splitlines()) == len(text.splitlines()) and len(changed) == 4
    tax = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
    ids = [c["id"] for c in tax["categories"]] + [s["id"] for c in tax["categories"] for s in c["subcategories"]]
    for canonical in ids:
        expected = {v: k for k, v in sanitized.ID_MAP.items()}.get(canonical, canonical)
        assert f"`{expected}`" in text, canonical
    for canonical in sanitized.SENSITIVE_IDS:
        assert canonical not in text


def test_id_mapping_is_consistent_and_round_trips():
    mapping = json.loads((eval2.PROMPT_DIR / "id_mapping.json").read_text(encoding="utf-8"))
    assert mapping["fictional_to_canonical"] == sanitized.ID_MAP
    assert {v: k for k, v in mapping["canonical_to_fictional"].items()} == sanitized.ID_MAP
    canonical = {"primary_category_id": "CAT_AUTO_SYSTEME", "category_ids": ["CAT_AUTO_SYSTEME", "CAT_FORFAIT_QUITTANCE"],
                 "subcategory_ids": ["SUB_OMEGAFLOW", "SUB_ARDEX_AUTO", "SUB_QUITTANCE_HIFAD_SIGNEE", "SUB_OTP"]}
    fictional = eval2.sanitized_light_response(dict(canonical, schema_version="x"))
    assert not set(fictional["subcategory_ids"]) & set(sanitized.SENSITIVE_IDS)
    assert sanitized.to_canonical_ids(fictional)["subcategory_ids"] == canonical["subcategory_ids"]
    assert sanitized.to_canonical_ids(["not", "a", "dict"]) == ["not", "a", "dict"]


# ===================================================================== dataset (D2)
def _sim(a, b):
    text = lambda i: (i["subject"] + " " + i["current_body"]).lower()  # noqa: E731
    return difflib.SequenceMatcher(None, text(a), text(b)).ratio()


def test_rewritten_cases_no_longer_mirror_their_prompt_examples():
    pairs = {"EVAL2-01": "STUDIO-EX-01", "EVAL2-04": "STUDIO-EX-09", "EVAL2-10": "STUDIO-EX-14", "EVAL2-17": "STUDIO-EX-04"}
    for case_id, example in pairs.items():
        assert _sim(CASES[case_id]["input"], STUDIO[example]["input"]) < 0.40, case_id
    worst = max(_sim(c["input"], STUDIO[e]["input"]) for c in DATA["cases"] for e in COMPACT_EXAMPLES)
    assert worst < 0.60  # no near-duplicate of any example actually present in the sanitised prompt


def test_label_status_and_no_label_hints_in_inputs():
    assert DATA["version"] == "0.2.0-draft.1" and DATA["review_status"] == "PENDING_CODEX_REVIEW"
    provisional = sorted(c["case_id"] for c in DATA["cases"] if c["label_status"] == "provisional")
    assert len(provisional) == 13 and "EVAL2-17" in provisional
    assert all(c["provisional_fields"] and c["provisional_reason"] for c in DATA["cases"] if c["label_status"] == "provisional")
    for c in DATA["cases"]:
        assert set(c["input"]) == {"sender", "subject", "current_body", "quoted_history", "attachments"}
        assert "CAT_" not in json.dumps(c["input"]) and "SUB_" not in json.dumps(c["input"])


# ===================================================================== mocked runner
def test_mock_run_sends_40_paced_sanitized_requests(tmp_path):
    report, captured, pauses = eval2.mock_run(tmp_path)
    system = (eval2.PROMPT_DIR / eval2.SYSTEM_FILE).read_text(encoding="utf-8")
    light = json.loads((eval2.PROMPT_DIR / "output_schema.light.gemini.json").read_text(encoding="utf-8"))
    assert len(captured) == 40 and report["requests_sent"] == 40
    for body in captured:
        assert body["model"] == LITE and body["store"] is False and body["system_instruction"] == system
        assert body["generation_config"] == {"thinking_level": "minimal", "max_output_tokens": 4096}
        assert body["response_format"]["schema"] == light and not eval2.payload_findings(body)
    assert len(pauses) == 39 and min(pauses) >= eval2.MIN_INTERVAL_SECONDS - 2.4 - 1e-9  # starts >= 5.1 s apart
    assert report["accounting"] == {"cases": 40, "executed_with_model_output": 40, "failed_execution": 0,
                                    "unexecuted": 0, "requests_sent": 40, "stop_reason": None,
                                    "contract_valid_outputs": 40, "contract_invalid_outputs": 0}
    assert report["all_cases"]["categories"]["primary_accuracy_end_to_end"] == 1.0
    assert report["slices"]["provisional"]["records"] == 13 and report["slices"]["unambiguous"]["records"] == 27
    assert report["focus_views"]["devis"]["support"] >= 10 and report["focus_views"]["devis"]["recall"] == 1.0
    text = json.dumps(report, ensure_ascii=False)
    assert "fake-stage2-key" not in text and "veuillez" not in text.lower() and "[DOSSIER_EVAL" not in text


def test_pacing_respects_rate_limits():
    plan = eval2.pacing_and_budget(eval2.prepared_requests(
        eval2.verify_dataset(eval2.DATASET, "facts", eval2.SyntheticRegistry.for_test_fixture(
            eval2.DATASET, "facts", {"gemini_harness"})), eval2.load_plan()[1]))
    assert plan["required_min_interval_seconds"] <= eval2.MIN_INTERVAL_SECONDS
    assert plan["effective_rpm"] <= 12 and plan["conservative_tpm"] <= 0.8 * 250_000
    assert plan["worst_case_total_usd"] <= eval2.CEILING_USD and plan["requests"] == 40


@pytest.mark.parametrize("status,reason", [(429, "rate_limited"), (401, "authentication_failure"),
                                           (403, "permission_failure"), (400, "provider_request_or_schema_rejected")])
def test_stop_on_blocking_provider_answers(tmp_path, status, reason):
    seen = []

    def respond(request):
        seen.append(1)
        return httpx.Response(status, json={"error": {"code": "x", "message": "m"}}) if len(seen) == 5 else _correct(request)

    report, captured, _ = eval2.mock_run(tmp_path, respond=respond)
    assert len(captured) == 5 and report["accounting"]["stop_reason"] == reason
    assert report["accounting"]["unexecuted"] == 35
    assert sum(r["final_status"] == "not_run_stopped" for r in report["per_case"]) == 35


def test_three_consecutive_execution_failures_stop_but_isolated_ones_do_not(tmp_path):
    report, captured, _ = eval2.mock_run(tmp_path, respond=lambda r: httpx.Response(503))
    assert len(captured) == 3 and report["accounting"]["stop_reason"] == "three_consecutive_execution_failures"
    n = {"i": 0}

    def flaky(request):
        n["i"] += 1
        return httpx.Response(500) if n["i"] % 3 else _correct(request)  # two failures, one success, repeat

    report, captured, _ = eval2.mock_run(tmp_path / "b", respond=flaky)
    assert len(captured) == 40 and report["accounting"]["stop_reason"] is None
    assert report["accounting"]["failed_execution"] > 0  # kept in the denominators, not hidden


def test_wrong_predictions_are_results_not_stops(tmp_path):
    def wrong(request):
        out = eval2.sanitized_light_response(CASES[_ref(request)]["expected_output"])
        out["primary_category_id"] = "CAT_A_QUALIFIER"  # wrong, and outside category_ids -> contract violation
        return _ok(out)

    report, captured, _ = eval2.mock_run(tmp_path, respond=wrong)
    assert len(captured) == 40 and report["accounting"]["stop_reason"] is None
    assert report["all_cases"]["categories"]["primary_accuracy_end_to_end"] < 1.0
    assert report["contract_violations"]["cases"] > 0


def test_budget_exhaustion_stops_before_any_request(tmp_path):
    report, captured, _ = eval2.mock_run(tmp_path, ceiling=0.02)  # below one worst-case reservation (~0.027)
    assert captured == [] and report["accounting"]["stop_reason"] == "budget"


def test_fictional_ids_are_mapped_back_before_canonical_validation(tmp_path):
    def respond(request):
        ref = _ref(request)
        out = eval2.sanitized_light_response(CASES[ref]["expected_output"])
        if ref == "EVAL2-38":  # a portal notification: answer with a fictional portal id
            out["subcategory_ids"] = [s for s in out["subcategory_ids"] if s != "SUB_AUTRES_PORTAILS"] + ["SUB_NOTIF_PORTAIL_A"]
        return _ok(out)

    report, _, _ = eval2.mock_run(tmp_path, respond=respond)
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-38")
    assert row["violations"] == 0 and row["subcategories_exact"] is False  # canonical SUB_OMEGAFLOW, valid but wrong


# ===================================================================== live entry point (HTTP mocked)
def _register_eval2(monkeypatch, tmp_path):
    digest = eval2.DATASET_SHA256
    data = json.loads((ROOT / "benchmarks/synthetic_dataset_registry.json").read_text(encoding="utf-8"))
    data["datasets"] = [d for d in data["datasets"] if d["sha256"] != digest]  # idempotent once registered
    data["datasets"].append({"sha256": digest, "file": "benchmarks/data/phase4_5_1/eval2_facts_dataset.json",
                             "dataset_kinds": ["facts"], "entry_points": ["gemini_harness"], "synthetic_basis": "t",
                             "registered_on": "t", "registered_in": "t", "review_status": "t"})
    path = tmp_path / "registry.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(synthetic_boundary, "REGISTRY_PATH", path)
    monkeypatch.setattr(synthetic_boundary, "REVIEWED_SCOPES",
                        synthetic_boundary.REVIEWED_SCOPES | {(digest, "facts", "gemini_harness")})


def _live_env(tmp_path, monkeypatch, binding_overrides=None, auth_overrides=None):
    monkeypatch.setattr(eval2.smoke, "forbidden_ledger_roots", lambda: [])
    sent = []
    real_client = httpx.Client
    monkeypatch.setattr(adapter_mod.httpx, "Client", lambda *a, **k: real_client(
        transport=httpx.MockTransport(lambda r: sent.append(1) or _correct(r))))
    original_run = eval2._run
    monkeypatch.setattr(eval2, "_run", lambda client, dataset, config: original_run(
        client, dataset, config, pace_clock=lambda: 0.0, pace_sleep=lambda s: None))  # no real 5.1 s waits
    auth = {"experiment_id": eval2.EXPERIMENT_ID, "ceiling_usd": eval2.CEILING_USD, "authorised_by": "owner",
            "authorisation_reference": "t", "dataset_sha256": eval2.DATASET_SHA256, "allowed_models": [LITE],
            "valid_until": "2099-12-31", "binding": {**eval2.BINDING, **(binding_overrides or {})},
            **(auth_overrides or {})}
    auth_path = tmp_path / "auth" / "eval2_auth.json"
    auth_path.parent.mkdir()
    auth_path.write_text(json.dumps(auth), encoding="utf-8")
    return auth_path, tmp_path / "durable" / "eval2_ledger.jsonl", sent


def test_live_runner_is_refused_without_the_reviewed_registration(tmp_path, monkeypatch):
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    monkeypatch.setattr(synthetic_boundary, "REVIEWED_SCOPES", frozenset(
        s for s in synthetic_boundary.REVIEWED_SCOPES if s[0] != eval2.DATASET_SHA256))
    with pytest.raises(synthetic_boundary.RegistryError):
        eval2.run_live(auth_path, ledger, eval2.CONFIRMATION)
    assert sent == [] and not ledger.exists() and not auth_path.with_name(auth_path.name + ".consumed").exists()


def test_live_runner_with_simulated_registration_sends_40_and_reports(tmp_path, monkeypatch):
    _register_eval2(monkeypatch, tmp_path)
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch)
    report = eval2.run_live(auth_path, ledger, eval2.CONFIRMATION)
    assert len(sent) == 40 and report["requests_sent"] == 40 and report["accounting"]["stop_reason"] is None
    assert inspect_ledger(ledger)["event_counts"]["reserve"] == 40
    assert (ledger.parent / "EVAL2_LIVE_REPORT.json").exists()
    with pytest.raises(eval2.Eval2Refused):
        eval2.run_live(auth_path, ledger, eval2.CONFIRMATION)  # never resume or re-run
    assert len(sent) == 40


@pytest.mark.parametrize("change", [
    {"binding": {"max_requests": 41}}, {"binding": {"min_interval_seconds": 1.0}}, {"binding": {"ceiling_usd": 5}},
    {"binding": {"system_sha256": "0" * 64}}, {"binding": {"schema_sha256": "0" * 64}},
    {"binding": {"id_mapping_sha256": "0" * 64}}, {"binding": {"mode": "free_tier_one_request_compat_light"}},
    {"auth": {"experiment_id": "P45-FREE-TIER-ONE-REQUEST-LIGHT"}}, {"auth": {"allowed_models": [LITE, "gemini-3.8-flash"]}},
    {"confirmation": "RUN P45-FREE-TIER-ONE-REQUEST-LIGHT: ONE REQUEST TO gemini-3.5-flash-lite"},
])
def test_live_runner_refuses_any_binding_difference(tmp_path, monkeypatch, change):
    _register_eval2(monkeypatch, tmp_path)
    auth_path, ledger, sent = _live_env(tmp_path, monkeypatch, change.get("binding"), change.get("auth"))
    with pytest.raises(eval2.Eval2Refused):
        eval2.run_live(auth_path, ledger, change.get("confirmation", eval2.CONFIRMATION))
    assert sent == [] and not ledger.exists()


# ===================================================================== metrics: credit rule and robustness (Codex fixes)
def _with(changes: dict):
    """Mock responder: correct answers except the given per-case modifications (applied to the provider answer)."""
    def respond(request):
        ref = _ref(request)
        out = eval2.sanitized_light_response(CASES[ref]["expected_output"])
        if ref in changes:
            changes[ref](out)
        return _ok(out)
    return respond


def test_correct_labels_with_an_invalid_contract_earn_no_credit(tmp_path):
    report, captured, _ = eval2.mock_run(tmp_path, respond=_with({"EVAL2-05": lambda o: o.update(email_summary_fr="")}))
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-05")
    assert row["final_status"] == "contract_violation" and row["credited"] is False
    assert row["predicted_primary"] == row["expected_primary"] and row["primary_ok"] is False  # right label, no credit
    cats = report["all_cases"]["categories"]
    assert cats["primary_accuracy_end_to_end"] == 39 / 40
    assert cats["primary_accuracy_valid_only"] == {"accuracy": 1.0, "denominator": 39}
    assert cats["per_category"]["CAT_DEVIS"]["recall"] < 1.0  # the missed expected category stays in recall
    assert report["focus_views"]["devis"]["false_negatives"] == ["EVAL2-05"]
    assert report["contract_violations"]["cases"] == 1 and report["accounting"]["contract_invalid_outputs"] == 1
    assert report["subcategories"]["exact_set_accuracy_end_to_end"] == 39 / 40
    assert report["all_cases"]["action_required"]["end_to_end_accuracy"] == 39 / 40


@pytest.mark.parametrize("name,change", [
    ("subcategory_ids_null", lambda o: o.update(subcategory_ids=None)),
    ("category_ids_missing", lambda o: o.pop("category_ids")),
    ("category_ids_string", lambda o: o.update(category_ids="CAT_DEVIS")),
    ("primary_not_string", lambda o: o.update(primary_category_id=42)),
    ("action_wrong_type", lambda o: o.update(business_action_required="yes")),
    ("urgency_facts_null", lambda o: o.update(urgency_facts=None)),
    ("evidence_null", lambda o: o.update(evidence=None)),
    ("subcategory_items_wrong_type", lambda o: o.update(subcategory_ids=[1, None, {"x": 1}])),
])
def test_malformed_fields_never_crash_the_report_and_stay_failures(tmp_path, name, change):
    report, captured, _ = eval2.mock_run(tmp_path, respond=_with({"EVAL2-09": change}))
    assert len(captured) == 40 and report["accounting"]["stop_reason"] is None
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-09")
    assert row["final_status"] == "contract_violation" and row["credited"] is False and row["violations"] > 0
    assert row["primary_ok"] is False and row["subcategories_exact"] is False
    assert report["all_cases"]["categories"]["primary_accuracy_end_to_end"] == 39 / 40
    assert report["sensitivity"]["excluding_EVAL2-14"]["all_cases"]["records"] == 39
    json.dumps(report)  # the complete report is serialisable


def test_sensitivity_analysis_excludes_eval2_14_in_every_scope(tmp_path):
    report, _, _ = eval2.mock_run(tmp_path)
    sens = report["sensitivity"]["excluding_EVAL2-14"]
    assert sens["all_cases"]["records"] == 39 and sens["unambiguous"]["records"] == 26
    assert sens["provisional"]["records"] == 13  # EVAL2-14 is unambiguous
    assert report["slices"]["unambiguous"]["records"] == 27 and report["slices"]["provisional"]["records"] == 13


def test_mocked_evaluation_with_both_codex_failure_scenarios_produces_a_complete_report(tmp_path):
    report, captured, _ = eval2.mock_run(tmp_path, respond=_with({
        "EVAL2-05": lambda o: o.update(email_summary_fr=""),        # correct labels, invalid contract
        "EVAL2-09": lambda o: o.update(subcategory_ids=None)}))     # malformed field
    assert len(captured) == 40 and report["accounting"]["contract_invalid_outputs"] == 2
    assert report["all_cases"]["categories"]["primary_accuracy_end_to_end"] == 38 / 40
    assert report["all_cases"]["categories"]["primary_accuracy_valid_only"]["denominator"] == 38
    for key in ("accounting", "all_cases", "slices", "subcategories", "focus_views", "sensitivity",
                "contract_violations", "latency_seconds", "per_case"):
        assert report[key] is not None
    assert {r["case_id"] for r in report["per_case"] if not r["credited"]} == {"EVAL2-05", "EVAL2-09"}
