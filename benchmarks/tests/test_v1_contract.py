"""MailFlow V1 12-field contract: validator, Python record, priority, prompt, pilot runner (offline only)."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

from mailflow_benchmark.gemini import adapter as adapter_mod
from mailflow_benchmark.gemini.budget import inspect_ledger
from mailflow_benchmark.gemini.execution import ExecutionBoundaryError
from mailflow_benchmark.v1_contract import (INTENTS, MODEL_REVIEW_REASONS, PROVIDER_SCHEMA, assemble, expected_v1,
                                            resolve_deadline, validate_v1)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
import build_v1_prompt as builder  # noqa: E402
import run_gemini_v1 as v1  # noqa: E402

TAX = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
CATS = {c["id"] for c in TAX["categories"]}
SUB_PARENT = {s["id"]: c["id"] for c in TAX["categories"] for s in c["subcategories"]}
CASES = {c["case_id"]: c for c in json.loads(v1.DATASET.read_text(encoding="utf-8"))["cases"]}
MSG = datetime(2026, 12, 1, 9, 0, tzinfo=timezone(timedelta(hours=1)))
USAGE = {"total_input_tokens": 7000, "total_output_tokens": 350, "total_thought_tokens": 0}


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-v1-key")


def email(cid):
    return {"message_ref": cid, **CASES[cid]["input"]}


def answer(cid, **changes):
    out = v1.v1_answer(CASES[cid]["expected_output"])
    out.update(changes)
    return out


def check(output, cid):
    return validate_v1(output, email(cid), CATS, SUB_PARENT)


# ===================================================================== validator
def test_correct_answers_have_no_hard_or_soft_findings():
    for cid in v1.PILOT_CASES:
        canonical = answer(cid)
        mapped = {**canonical, "subcategory_ids": [{"SUB_NOTIF_PORTAIL_A": "SUB_OMEGAFLOW"}.get(s, s)
                                                  for s in canonical["subcategory_ids"]]}
        assert check(mapped, cid) == ([], []), cid


@pytest.mark.parametrize("changes,code", [
    ({"primary_category_id": "CAT_INCONNUE"}, "V1-H-UNKNOWN-CATEGORY:$.primary_category_id"),
    ({"primary_category_id": "CAT_FACTURE"}, "V1-H-PRIMARY-NOT-IN-CATEGORIES:$.primary_category_id"),
    ({"subcategory_ids": ["SUB_FACTURE_FINALE"]}, "V1-H-SUBCATEGORY-PARENT:$.subcategory_ids[]"),
    ({"subcategory_ids": ["SUB_X"]}, "V1-H-UNKNOWN-SUBCATEGORY:$.subcategory_ids[]"),
    ({"category_ids": []}, "V1-H-CATEGORY-COUNT:$.category_ids"),
    ({"requested_actions": ["APPROVE"]}, "V1-H-UNKNOWN-INTENT:$.requested_actions[]"),
    ({"requested_actions": []}, "V1-H-INTENT-COUNT:$.requested_actions"),
    ({"review_reasons": ["OTHER"]}, "V1-H-UNKNOWN-REVIEW-REASON:$.review_reasons[]"),
    ({"summary_fr": " "}, "V1-H-SUMMARY-EMPTY:$.summary_fr"),
    ({"summary_fr": "x" * 401}, "V1-H-SUMMARY-TOO-LONG:$.summary_fr"),
    ({"subcategory_ids": None}, "V1-H-SCHEMA-TYPE:$.subcategory_ids"),
    ({"action_required": "yes"}, "V1-H-SCHEMA-TYPE:$.action_required"),
])
def test_hard_rules_make_the_contract_invalid_with_codes_but_no_values(changes, code):
    hard, _ = check(answer("EVAL2-01", **changes), "EVAL2-01")
    assert code in hard
    assert not any(v in " ".join(hard) for v in ("CAT_INCONNUE", "APPROVE", "yes", "xxxx", "SUB_X"))


def test_soft_findings_keep_the_contract_valid():
    out = answer("EVAL2-15")
    out["vehicle_immobilised"] = {"value": True, "quote": "le véhicule est bloqué depuis longtemps"}  # not verbatim
    out["request_quote"] = "phrase inventée"
    hard, soft = check(out, "EVAL2-15")
    assert hard == [] and "V1-S-QUOTE-NOT-FOUND:$.vehicle_immobilised.quote" in soft
    assert "V1-S-QUOTE-NOT-FOUND:$.request_quote" in soft
    out = answer("EVAL2-15", vehicle_immobilised={"value": True, "quote": None})
    assert "V1-S-FACT-TRUE-WITHOUT-QUOTE:$.vehicle_immobilised" in check(out, "EVAL2-15")[1]
    out = answer("EVAL2-15", deadline={"today_or_past": True, "text": None})
    assert "V1-S-DEADLINE-TODAY-WITHOUT-TEXT:$.deadline" in check(out, "EVAL2-15")[1]
    out = answer("EVAL2-12", action_required=None, review_reasons=[])
    assert "V1-S-ACTION-UNKNOWN-WITHOUT-REASON:$.action_required" in check(out, "EVAL2-12")[1]


# ===================================================================== record, evidence and priority
def record(cid, out=None, store=False, msg=MSG):
    out = out or answer(cid)
    hard, soft = check(out, cid)
    return assemble(out, email(cid), hard, soft, msg, store_content=store)


def test_unverified_positive_urgency_never_escalates_nor_becomes_false():
    out = answer("EVAL2-34", complaint_or_escalation={"value": True, "quote": "la direction est furieuse"})
    rec = record("EVAL2-34", out)
    fact = rec["facts"]["complaint_or_escalation"]
    assert rec["contract"]["valid"] and fact["predicted"] is True and fact["confirmed"] is None
    assert rec["priority"]["level"] == "P2" and "complaint_or_escalation" in rec["priority"]["escalation_withheld_unverified"]
    assert rec["review"]["required"] and "URGENCY_UNVERIFIED" in rec["review"]["reasons"]
    assert record("EVAL2-34")["priority"]["level"] == "P1"  # verified evidence does escalate


def test_history_only_urgency_does_not_count():
    cid = "EVAL2-32"  # immobilisation stated only in the quoted history
    quote = "le véhicule est immobilisé chez nous depuis dix jours"
    out = {**v1.v1_answer(CASES[cid]["expected_output"]), "vehicle_immobilised": {"value": True, "quote": quote}}
    hard, soft = check(out, cid)
    assert "V1-S-QUOTE-ONLY-IN-HISTORY:$.vehicle_immobilised.quote" in soft
    rec = assemble(out, email(cid), hard, soft, MSG)
    assert rec["facts"]["vehicle_immobilised"]["confirmed"] is None and rec["priority"]["level"] != "P1"


def test_deadline_is_resolved_against_the_message_date_never_the_execution_date():
    assert resolve_deadline("avant ce soir", MSG) == (True, "same_day_phrase")
    assert resolve_deadline("sous 72 heures", MSG) == (None, "relative_or_unresolved")
    assert resolve_deadline("demain", MSG) == (False, "future_phrase")
    assert resolve_deadline("avant le 02/12/2026", MSG)[0] is False
    later = datetime(2026, 12, 3, 9, 0, tzinfo=MSG.tzinfo)
    assert resolve_deadline("avant le 02/12/2026", later)[0] is True  # depends only on the message date given
    old = datetime(2024, 1, 5, 9, 0, tzinfo=MSG.tzinfo)
    assert resolve_deadline("avant le 06/01/2024", old)[0] is False  # an old email is judged at its own date


def test_contradicted_deadline_goes_to_review_without_escalation():
    out = answer("EVAL2-01")
    body_phrase = "pouvez-vous valider ce chiffrage aujourd'hui"
    assert body_phrase in CASES["EVAL2-01"]["input"]["current_body"]
    rec = record("EVAL2-01", {**out, "deadline": {"today_or_past": True, "text": "Bien à vous."}})
    assert rec["facts"]["deadline_today_or_past"]["confirmed"] is None and rec["priority"]["level"] != "P1"
    assert "URGENCY_UNVERIFIED" in rec["review"]["reasons"]


@pytest.mark.parametrize("action,reasons,level", [(None, ["MISSING_CONTEXT"], "P3"), (False, [], "P4"),
                                                  (False, ["AMBIGUOUS_REQUEST"], "P3"), (True, [], "P2")])
def test_priority_mapping_never_puts_unknown_or_review_cases_in_p4(action, reasons, level):
    out = answer("EVAL2-12", action_required=action, review_reasons=reasons)
    out["complaint_or_escalation"] = {"value": False, "quote": None}
    out["deadline"] = {"today_or_past": False, "text": None}
    rec = record("EVAL2-12", out)
    assert rec["priority"]["level"] == level and rec["priority"]["rule_status"].startswith("PROPOSED")


def test_contract_invalid_records_get_no_priority_and_stay_visible_for_review():
    rec = record("EVAL2-01", answer("EVAL2-01", primary_category_id="CAT_X"))
    assert not rec["contract"]["valid"] and rec["priority"]["level"] is None and rec["classification"] is None
    assert rec["review"]["required"] and "CONTRACT_INVALID" in rec["review"]["reasons"]


# ===================================================================== attachments and document analysis
def test_attachment_states_are_distinct_and_never_claim_analysis():
    rec = record("EVAL2-01")
    att, doc = rec["attachments"], rec["document_analysis"]
    assert att["present"] and att["items"][0]["document_type_candidate"] == "DOC_DEVIS"
    assert att["items"][0]["candidate_basis"] == "FILENAME_ONLY" and att["items"][0]["content_analyzed"] is False
    assert doc["needed"] is True and doc["completed"] is False and doc["status"] == "to_read"


def test_attachment_presence_alone_does_not_require_analysis():
    cid = "EVAL2-36"  # informational copy with a report attached, no action expected
    rec = record(cid, answer(cid))
    assert rec["attachments"]["present"] and rec["document_analysis"]["needed"] is False


def test_missing_attachment_is_not_dismissed_by_an_unrelated_attachment():
    out = answer("EVAL2-26", review_reasons=["MISSING_ATTACHMENT"])
    rec = record("EVAL2-26", out)
    assert rec["attachments"]["present"] and rec["document_analysis"]["missing_attachment_reported"] is True
    assert "MISSING_ATTACHMENT" in rec["review"]["reasons"]
    rec = record("EVAL2-05")  # announced but absent, no attachment at all
    assert rec["document_analysis"]["status"] == "awaited_missing" and rec["document_analysis"]["needed"] is None


def test_content_is_stored_only_for_fictional_evaluation_runs():
    plain, stored = record("EVAL2-01"), record("EVAL2-01", store=True)
    text = json.dumps(plain, ensure_ascii=False)
    assert "summary_fr" not in plain and "chiffrage" not in text and "devis_" not in text
    assert stored["summary_fr"] and any("quote" in e for e in stored["evidence"])


def test_expected_projection_matches_canonical_labels():
    e = expected_v1(CASES["EVAL2-15"]["expected_output"])
    assert e["vehicle_immobilised"] is True and e["deadline_today_or_past"] is True and e["review_required"] is False


# ===================================================================== prompt and schema
def test_v1_prompt_is_reproducible_clean_and_defines_every_vocabulary():
    built = builder.build()
    for name, text in built.items():
        assert (builder.OUT / name).read_bytes() == text.encode("utf-8"), name
    for name, digest in v1.PINNED_FILES.items():
        assert hashlib.sha256((v1.PROMPT_DIR / name).read_bytes()).hexdigest() == digest
    prompt = built["compact_v1.system.md"]
    fictional = {"SUB_QUITTANCE_HIFAD_SIGNEE": "SUB_QUITTANCE_PROC_RAPIDE_SIGNEE", "SUB_OMEGAFLOW": "SUB_NOTIF_PORTAIL_A",
                 "SUB_ARDEX_AUTO": "SUB_NOTIF_PORTAIL_B"}
    for ident in sorted(CATS) + sorted(fictional.get(s, s) for s in SUB_PARENT) + list(INTENTS) + list(MODEL_REVIEW_REASONS):
        assert f"`{ident}`" in prompt, ident
    assert json.loads(built["output_schema.v1.gemini.json"]) == PROVIDER_SCHEMA
    for removed in ("request_identifiers", "evidence_ids", "requires_review", "document_content_analyzed"):
        assert removed not in prompt
    assert len(PROVIDER_SCHEMA["required"]) == 12


# ===================================================================== pilot runner (mocked HTTP)
def test_mock_pilot_sends_exactly_the_8_pinned_cases(tmp_path):
    report, captured, pauses = v1.mock_run(tmp_path)
    system = (v1.PROMPT_DIR / v1.SYSTEM_FILE).read_text(encoding="utf-8")
    schema = json.loads((v1.PROMPT_DIR / v1.SCHEMA_FILE).read_text(encoding="utf-8"))
    assert len(captured) == 8 and [r["case_id"] for r in report["per_case"]] == list(v1.PILOT_CASES)
    assert all(b["system_instruction"] == system and b["response_format"]["schema"] == schema
               and b["generation_config"] == {"thinking_level": "minimal", "max_output_tokens": 4096}
               and b["store"] is False and not v1.payload_findings(b) for b in captured)
    assert min(pauses) >= v1.MIN_INTERVAL_SECONDS - 2.4 - 1e-9
    assert report["pilot_gates_passed"] and report["hard_violations_by_rule"] == {}
    assert all(r["summary_fr"] for r in report["per_case"])  # fictional run: summaries kept (D8)


def _respond(changes):
    def handle(request):
        ref = json.loads(json.loads(request.content)["input"].split("<email_non_fiable>\n")[1]
                         .split("\n</email_non_fiable>")[0])["message_ref"]
        out = v1.v1_answer(CASES[ref]["expected_output"])
        if ref in changes:
            changes[ref](out)
        return httpx.Response(200, json={"status": "completed", "usage": USAGE, "steps": [
            {"type": "model_output", "content": [{"type": "text", "text": json.dumps(out)}]}]})
    return handle


def test_invalid_outputs_fail_the_gates_and_the_report_stays_complete(tmp_path):
    report, captured, _ = v1.mock_run(tmp_path, respond=_respond({
        "EVAL2-01": lambda o: o.update(primary_category_id="CAT_X"),
        "EVAL2-12": lambda o: o.update(subcategory_ids=None)}))
    assert len(captured) == 8 and report["accounting"]["contract_valid"] == 6
    assert report["pilot_gates"]["contract_valid_at_least_7_of_8"] is False and not report["pilot_gates_passed"]
    assert report["categories"]["primary_correct"] == 6
    assert report["hard_violations_by_rule"] == {"V1-H-PRIMARY-NOT-IN-CATEGORIES": 1, "V1-H-SCHEMA-TYPE": 1,
                                                 "V1-H-UNKNOWN-CATEGORY": 1}
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-01")
    assert row["priority"] is None and "CONTRACT_INVALID" in row["review_reasons"]
    assert report["unflagged_important_misses"] == []  # invalid outputs are routed to review, not hidden


def test_soft_findings_are_reported_separately_and_block_unsupported_escalation(tmp_path):
    report, _, _ = v1.mock_run(tmp_path, respond=_respond({
        "EVAL2-34": lambda o: o.update(complaint_or_escalation={"value": True, "quote": "texte inventé"})}))
    assert report["accounting"]["contract_valid"] == 8 and report["hard_violations_by_rule"] == {}
    assert report["soft_findings_by_rule"] == {"V1-S-QUOTE-NOT-FOUND": 1}
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-34")
    assert row["priority"] == "P2" and "URGENCY_UNVERIFIED" in row["review_reasons"]
    assert report["unsupported_urgency_escalations"] == []


def test_case_subset_must_belong_to_the_verified_dataset(tmp_path, monkeypatch):
    monkeypatch.setattr(v1, "PILOT_CASES", ("EVAL2-01", "EVAL2-99"))  # the pinned plan refuses a changed subset
    with pytest.raises(v1.V1Refused):
        v1.mock_run(tmp_path)
    from mailflow_benchmark.gemini.harness import run_benchmark
    from mailflow_benchmark.gemini.execution import verify_dataset
    from mailflow_benchmark.synthetic_boundary import SyntheticRegistry
    dataset = verify_dataset(v1.DATASET, "facts", SyntheticRegistry.load())
    client = adapter_mod.GeminiInteractionsClient(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    from mailflow_benchmark.gemini.config import ExperimentConfig
    cfg = ExperimentConfig(**{**v1.PINNED_CONFIG, "escalation_triggers": ()})
    for bad in (("EVAL2-01", "EVAL2-99"), (), ("EVAL2-01", "EVAL2-01")):  # the harness guard itself
        with pytest.raises(ExecutionBoundaryError):
            run_benchmark(cfg, dataset, client, variants_dir=v1.PROMPT_DIR, provider_schema_file=v1.SCHEMA_FILE,
                          case_ids=bad)


def _live_env(tmp_path, monkeypatch, binding=None, changes=None):
    monkeypatch.setattr(v1.smoke, "forbidden_ledger_roots", lambda: [])
    sent = []
    real_client = httpx.Client
    handler = _respond(changes or {})
    monkeypatch.setattr(adapter_mod.httpx, "Client", lambda *a, **k: real_client(
        transport=httpx.MockTransport(lambda r: sent.append(1) or handler(r))))
    original = v1._run
    monkeypatch.setattr(v1, "_run", lambda client, dataset, config: original(
        client, dataset, config, pace_clock=lambda: 0.0, pace_sleep=lambda s: None))
    auth = {"experiment_id": v1.EXPERIMENT_ID, "ceiling_usd": v1.CEILING_USD, "authorised_by": "owner",
            "authorisation_reference": "t", "dataset_sha256": v1.DATASET_SHA256, "allowed_models": [v1.MODEL],
            "valid_until": "2099-12-31", "binding": {**v1.BINDING, **(binding or {})}}
    path = tmp_path / "auth" / "v1_auth.json"
    path.parent.mkdir()
    path.write_text(json.dumps(auth), encoding="utf-8")
    return path, tmp_path / "durable" / "v1_ledger.jsonl", sent


def test_live_pilot_with_mocked_http_sends_8_and_writes_the_report(tmp_path, monkeypatch):
    auth, ledger, sent = _live_env(tmp_path, monkeypatch)
    report = v1.run_live(auth, ledger, v1.CONFIRMATION)
    assert len(sent) == 8 and report["pilot_gates_passed"]
    assert inspect_ledger(ledger)["event_counts"]["reserve"] == 8 and (ledger.parent / "V1_PILOT_LIVE_REPORT.json").exists()


@pytest.mark.parametrize("binding", [{"case_ids": list(v1.PILOT_CASES[:7]) + ["EVAL2-02"]}, {"max_requests": 9},
                                     {"schema_sha256": "0" * 64}, {"message_datetime": "2026-12-05T09:00:00+01:00"},
                                     {"record_version": "other"}])
def test_live_pilot_refuses_any_binding_difference(tmp_path, monkeypatch, binding):
    auth, ledger, sent = _live_env(tmp_path, monkeypatch, binding)
    with pytest.raises(v1.V1Refused):
        v1.run_live(auth, ledger, v1.CONFIRMATION)
    assert sent == [] and not ledger.exists()


# ===================================================================== Codex review reproductions (fixes 1-3)
def test_codex_bonjour_quote_does_not_support_immobilisation(tmp_path):
    """Reproduction: vehicle_immobilised=true with quote 'Bonjour' used to give P1, no review, all gates passed."""
    assert "Bonjour" in CASES["EVAL2-04"]["input"]["current_body"]
    out = answer("EVAL2-04", vehicle_immobilised={"value": True, "quote": "Bonjour"})
    hard, soft = check(out, "EVAL2-04")
    assert hard == [] and "V1-S-QUOTE-DOES-NOT-SUPPORT:$.vehicle_immobilised.quote" in soft
    rec = assemble(out, email("EVAL2-04"), hard, soft, MSG)
    fact = rec["facts"]["vehicle_immobilised"]
    assert fact["quote_status"] == "CURRENT_BODY" and fact["support"] == "insufficient"
    assert fact["predicted"] is True and fact["confirmed"] is None  # kept, unconfirmed, never false
    assert rec["priority"]["level"] != "P1" and "URGENCY_UNVERIFIED" in rec["review"]["reasons"]
    report, _, _ = v1.mock_run(tmp_path, respond=_respond({
        "EVAL2-04": lambda o: o.update(vehicle_immobilised={"value": True, "quote": "Bonjour"})}))
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-04")
    assert row["priority"] == "P2" and row["review_required"] and report["soft_findings_by_rule"] == {
        "V1-S-QUOTE-DOES-NOT-SUPPORT": 1}


def test_deadline_text_without_a_deterministic_basis_does_not_support_today():
    out = answer("EVAL2-04", deadline={"today_or_past": True, "text": "Bonjour"})
    hard, soft = check(out, "EVAL2-04")
    assert "V1-S-QUOTE-DOES-NOT-SUPPORT:$.deadline.text" in soft
    rec = assemble(out, email("EVAL2-04"), hard, soft, MSG)
    assert rec["facts"]["deadline_today_or_past"]["confirmed"] is None and rec["priority"]["level"] != "P1"


@pytest.mark.parametrize("support", ["insufficient", "ambiguous"])
def test_urgency_gate_checks_the_actual_p1_basis(tmp_path, monkeypatch, support):
    """A P1 whose cited basis is not supported (no cue, or negated/conditional wording) must fail the gate."""
    real = v1.assemble

    def forced(output, email_, hard, soft, message_dt, **kw):
        rec = real(output, email_, hard, soft, message_dt, **kw)
        if email_.get("message_ref") == "EVAL2-15":
            rec["facts"]["vehicle_immobilised"]["support"] = support
            rec["priority"]["level"], rec["priority"]["basis"] = "P1", ["supported:vehicle_immobilised"]
        return rec

    monkeypatch.setattr(v1, "assemble", forced)
    report, _, _ = v1.mock_run(tmp_path)
    assert report["unsupported_urgency_escalations"] == ["EVAL2-15"]
    assert report["pilot_gates"]["no_unsupported_urgency_escalation"] is False and not report["pilot_gates_passed"]


def test_codex_important_category_miss_without_review_fails_the_gate(tmp_path):
    """Reproduction: EVAL2-04 answered as valid informational with action=true; Devis missed, no review."""
    report, _, _ = v1.mock_run(tmp_path, respond=_respond({"EVAL2-04": lambda o: o.update(
        primary_category_id="CAT_INFO_SUIVI", category_ids=["CAT_INFO_SUIVI"], subcategory_ids=["SUB_INFO_GENERALE"],
        action_required=True, review_reasons=[])}))
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-04")
    assert row["contract_valid"] and not row["review_required"]
    assert report["categories"]["primary_correct"] == 7  # primary accuracy alone would still pass
    assert "EVAL2-04" in report["focus_views"]["devis"]["false_negatives"]
    assert report["unflagged_important_misses"] == ["EVAL2-04"]
    assert report["pilot_gates"]["no_unflagged_important_misses"] is False and not report["pilot_gates_passed"]


def test_codex_malformed_review_reasons_through_the_live_pilot_entry_point(tmp_path, monkeypatch):
    """Reproduction: action_required=null with review_reasons=[{}] used to crash the evaluation."""
    auth, ledger, sent = _live_env(tmp_path, monkeypatch, changes={
        "EVAL2-12": lambda o: o.update(action_required=None, review_reasons=[{}])})
    report = v1.run_live(auth, ledger, v1.CONFIRMATION)
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-12")
    assert len(sent) == 8 and row["final_status"] == "contract_violation" and not row["contract_valid"]
    assert "V1-H-UNKNOWN-REVIEW-REASON:$.review_reasons[]" in row["hard"]
    assert row["primary_ok"] is False and row["predicted_primary"] is None  # no classification credit
    assert row["review_required"] and "CONTRACT_INVALID" in row["review_reasons"] and row["priority"] is None
    assert report["accounting"]["contract_valid"] == 7 and (ledger.parent / "V1_PILOT_LIVE_REPORT.json").exists()


# ===================================================================== documented operator procedure (fix 4)
def _use_profile(monkeypatch, name):
    for key, value in v1.profile_globals(name).items():
        monkeypatch.setattr(v1, key, value)


@pytest.mark.parametrize("heading,profile,command", [
    ("## 8. Historical operator procedure: MailFlow V1 pilot", "pilot-8", "run_gemini_v1.py --live"),
    ("## 9. Historical operator procedure: full V1 regression", "eval2-40", "run_gemini_v1.py --profile eval2-40 --live"),
])
def test_documented_v1_procedure_matches_the_pinned_binding_and_passes_preflight(tmp_path, monkeypatch, heading,
                                                                                  profile, command):
    import re
    _use_profile(monkeypatch, profile)
    doc = (ROOT / "docs/STAGE2_EVAL2_READINESS.md").read_text(encoding="utf-8")
    section = doc[doc.index(heading):]
    template = re.search(r"```json\n(.*?)\n```", section, re.S).group(1)
    ps = re.search(r"```powershell\n(.*?)\n```", section, re.S).group(1)
    auth = json.loads(template.replace("<owner>", "doc test").replace("<written approval reference>", "doc test")
                      .replace("<YYYY-MM-DD>", "2099-12-31"))
    assert auth["binding"] == v1.BINDING and auth["experiment_id"] == v1.EXPERIMENT_ID
    assert auth["ceiling_usd"] == v1.CEILING_USD and auth["dataset_sha256"] == v1.DATASET_SHA256
    assert re.search(r'--confirm "([^"]+)"', ps).group(1) == v1.CONFIRMATION
    assert command in ps and "GEMINI_API_KEY" in ps and "Read-Host" in ps
    # executed procedures are explicitly marked consumed; none is active after the evaluation closure
    assert "## 6. Authorisation template and operator commands (consumed, do not use)" in doc
    assert "MailFlow V1 pilot `P45-V1-PILOT-8` (consumed, do not use)" in doc
    assert doc.count("Active operator procedure") == 0 and "full V1 regression `P45-V1-EVAL2-40` (consumed, do not use)" in doc
    assert "(consumed, do not use)" in (ROOT / "docs/FREE_TIER_ONE_REQUEST_COMPLETION_REPORT.md").read_text(encoding="utf-8")
    # the documented authorisation passes the real preflight up to the key check (no key, nothing created)
    monkeypatch.setattr(v1.smoke, "forbidden_ledger_roots", lambda: [])
    monkeypatch.delenv("GEMINI_API_KEY")
    path = tmp_path / "auth.json"
    path.write_text(json.dumps(auth), encoding="utf-8")
    ledger = tmp_path / "durable" / "v1.jsonl"
    with pytest.raises(v1.V1Refused, match="GEMINI_API_KEY"):
        v1.preflight(path, ledger, v1.CONFIRMATION)
    assert not ledger.exists() and not path.with_name(path.name + ".consumed").exists()


# ===================================================================== evidence polarity (Codex final review)
def _fictional(body, history=""):
    """In-memory fictional email (EVAL2-15 metadata, body replaced); nothing on disk is touched."""
    return {"message_ref": "FICT-POLARITY", **CASES["EVAL2-15"]["input"], "subject": "Dossier fictif",
            "current_body": body, "quoted_history": history, "attachments": []}


def _neutral(**changes):
    """A valid V1 answer with action_required=true and no urgency signal except the ones under test."""
    out = answer("EVAL2-15", request_quote=None, deadline={"today_or_past": False, "text": None},
                 vehicle_immobilised={"value": False, "quote": None},
                 complaint_or_escalation={"value": False, "quote": None}, review_reasons=[])
    assert out["action_required"] is True
    out.update(changes)
    return out


def _record(body, field, value, history=""):
    email_ = _fictional(body, history)
    out = _neutral(**{field: value})
    hard, soft = validate_v1(out, email_, CATS, SUB_PARENT)
    assert hard == []
    return assemble(out, email_, hard, soft, MSG), soft


IMM, COMP = "vehicle_immobilised", "complaint_or_escalation"
BLOCKED = [  # (body, field, value, fact key, expected support, expected soft rule)
    ("Bonjour,\nLe vehicule est chez nous.", IMM, {"value": True, "quote": "Bonjour"}, IMM, "insufficient",
     "V1-S-QUOTE-DOES-NOT-SUPPORT"),
    ("Bonjour,\nLe vehicule n'est pas immobilise.", IMM, {"value": True, "quote": "Le vehicule n'est pas immobilise"},
     IMM, "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Si le vehicule est immobilise, prevenez-nous.", IMM,
     {"value": True, "quote": "Si le vehicule est immobilise, prevenez-nous"}, IMM, "ambiguous",
     "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    # the model quotes only the keyword: the surrounding current-message sentence is still checked
    ("Le véhicule n'est pas immobilisé.", IMM, {"value": True, "quote": "immobilisé"}, IMM, "ambiguous",
     "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Prevenez-nous si le vehicule est immobilise.", IMM, {"value": True, "quote": "le vehicule est immobilise"},
     IMM, "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Le vehicule n'est pas, a ce jour, immobilise.", IMM, {"value": True, "quote": "immobilise"}, IMM, "ambiguous",
     "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Le vehicule est-il immobilise ?", IMM, {"value": True, "quote": "Le vehicule est-il immobilise"}, IMM,
     "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Pouvez-vous confirmer que le vehicule est immobilise ?", IMM,
     {"value": True, "quote": "le vehicule est immobilise"}, IMM, "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Le vehicule a ete debloque.", IMM, {"value": True, "quote": "Le vehicule a ete debloque"}, IMM, "insufficient",
     "V1-S-QUOTE-DOES-NOT-SUPPORT"),
    ("Ce n'est pas une reclamation.", COMP, {"value": True, "quote": "Ce n'est pas une reclamation"}, COMP,
     "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Nous ne contestons pas le rapport.", COMP, {"value": True, "quote": "contestons"}, COMP, "ambiguous",
     "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Si nous n'avons pas de retour, nous contesterons le rapport.", COMP,
     {"value": True, "quote": "nous contesterons le rapport"}, COMP, "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Le delai n'est pas depasse.", "deadline", {"today_or_past": True, "text": "Le delai n'est pas depasse"},
     "deadline_today_or_past", "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Si le dossier est pret aujourd'hui, envoyez-le.", "deadline", {"today_or_past": True, "text": "aujourd'hui"},
     "deadline_today_or_past", "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Ce n'est pas pour aujourd'hui.", "deadline", {"today_or_past": True, "text": "aujourd'hui"},
     "deadline_today_or_past", "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Le delai est-il depasse ?", "deadline", {"today_or_past": True, "text": "Le delai est-il depasse"},
     "deadline_today_or_past", "ambiguous", "V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL"),
    ("Merci de nous envoyer le fichier.", "deadline", {"today_or_past": True, "text": "le fichier"},
     "deadline_today_or_past", "insufficient", "V1-S-QUOTE-DOES-NOT-SUPPORT"),
]


@pytest.mark.parametrize("body,field,value,fact,support,rule", BLOCKED)
def test_unsupported_urgency_evidence_stays_visible_goes_to_review_and_never_sets_p1(body, field, value, fact,
                                                                                     support, rule):
    rec, soft = _record(body, field, value)
    item = rec["facts"][fact]
    assert item["quote_status"] == "CURRENT_BODY" and item["support"] == support
    assert item["predicted"] is True and item["confirmed"] is None  # the model's claim is kept, as uncertain
    assert any(s.startswith(rule + ":") for s in soft)
    assert rec["priority"]["level"] == "P2" and rec["priority"]["basis"] == ["action_required_without_verified_p1_signal"]
    assert rec["review"]["required"] and "URGENCY_UNVERIFIED" in rec["review"]["reasons"]


AFFIRMED = [
    ("Le vehicule est immobilise depuis hier.", IMM, {"value": True, "quote": "Le vehicule est immobilise"}, IMM),
    ("Le véhicule de notre client est immobilisé en fourrière.", IMM,
     {"value": True, "quote": "Le véhicule de notre client est immobilisé en fourrière"}, IMM),
    # unrelated negation in another clause does not negate the affirmative statement
    ("Pas de reponse; le vehicule est immobilise.", IMM, {"value": True, "quote": "le vehicule est immobilise"}, IMM),
    ("Nous n'avons pas de reponse et le vehicule est immobilise.", IMM,
     {"value": True, "quote": "le vehicule est immobilise"}, IMM),
    ("Le vehicule ne roule plus depuis l'accident.", IMM, {"value": True, "quote": "Le vehicule ne roule plus"}, IMM),
    ("Le vehicule est immobilise depuis plus de 10 jours.", IMM,
     {"value": True, "quote": "Le vehicule est immobilise depuis plus de 10 jours"}, IMM),
    ("Nous contestons le montant retenu.", COMP, {"value": True, "quote": "Nous contestons le montant retenu"}, COMP),
    ("Merci de nous transmettre le rapport aujourd'hui.", "deadline", {"today_or_past": True, "text": "aujourd'hui"},
     "deadline_today_or_past"),
    ("Merci de nous transmettre le rapport aujourd'hui si possible.", "deadline",
     {"today_or_past": True, "text": "aujourd'hui si possible"}, "deadline_today_or_past"),
    ("Pourriez-vous nous transmettre le rapport aujourd'hui ?", "deadline",
     {"today_or_past": True, "text": "aujourd'hui"}, "deadline_today_or_past"),
    ("Le delai est depasse depuis hier.", "deadline", {"today_or_past": True, "text": "Le delai est depasse"},
     "deadline_today_or_past"),
]


@pytest.mark.parametrize("body,field,value,fact", AFFIRMED)
def test_affirmative_current_urgency_is_preserved(body, field, value, fact):
    rec, soft = _record(body, field, value)
    assert rec["facts"][fact]["support"] == "supported" and rec["facts"][fact]["confirmed"] is True
    assert soft == [] and rec["priority"]["level"] == "P1" and rec["priority"]["basis"] == [f"supported:{fact}"]
    assert not rec["review"]["required"]


def test_quoted_history_never_establishes_current_urgency():
    rec, soft = _record("Merci de votre retour.", IMM, {"value": True, "quote": "Le vehicule est immobilise."},
                        history="> Le vehicule est immobilise.")
    fact = rec["facts"][IMM]
    assert fact["quote_status"] == "QUOTED_HISTORY" and fact["support"] == "unverified" and fact["confirmed"] is None
    assert "V1-S-QUOTE-ONLY-IN-HISTORY:$.vehicle_immobilised.quote" in soft
    assert rec["priority"]["level"] != "P1" and "URGENCY_UNVERIFIED" in rec["review"]["reasons"]


def test_eval2_reference_answers_keep_their_priorities():
    """The polarity check must not change any of the 40 registered reference answers (no review, same P1 set)."""
    p1 = set()
    for cid in CASES:
        out = v1.v1_answer(CASES[cid]["expected_output"])
        hard, soft = validate_v1(out, email(cid), CATS, SUB_PARENT)
        assert not [s for s in soft if ("NEGATED-OR-CONDITIONAL" in s or "DOES-NOT-SUPPORT" in s)
                    and not s.endswith("$.is_reminder.quote")], cid  # reminder rule unchanged (cannot set P1)
        if assemble(out, email(cid), hard, soft, MSG)["priority"]["level"] == "P1":
            p1.add(cid)
    assert p1 == {"EVAL2-01", "EVAL2-13", "EVAL2-15", "EVAL2-23", "EVAL2-34"}


def test_negated_and_conditional_evidence_through_the_mocked_pilot(tmp_path, monkeypatch):
    """Real verified dataset and harness; fictional sentences are appended only to the in-memory copies that
    VerifiedDataset.cases() returns (its digest check still runs on the stored bytes; no file is touched)."""
    from mailflow_benchmark.gemini.execution import VerifiedDataset
    real_cases = VerifiedDataset.cases

    def amended(self):
        cases = real_cases(self)
        for case in cases:
            if case["case_id"] in extra:
                case["input"]["current_body"] += "\n" + extra[case["case_id"]]
        return cases

    extra = {"EVAL2-04": "Le vehicule n'est pas immobilise.",
             "EVAL2-08": "Si nous n'avons pas de retour, nous contesterons le rapport.",
             "EVAL2-10": "Le delai n'est pas depasse."}
    monkeypatch.setattr(VerifiedDataset, "cases", amended)
    report, captured, _ = v1.mock_run(tmp_path, respond=_respond({
        "EVAL2-04": lambda o: o.update(vehicle_immobilised={"value": True, "quote": "immobilise"}),
        "EVAL2-08": lambda o: o.update(complaint_or_escalation={"value": True, "quote": "nous contesterons le rapport"}),
        "EVAL2-10": lambda o: o.update(action_required=True,
                                       deadline={"today_or_past": True, "text": "Le delai n'est pas depasse"})}))
    sent = [json.dumps(b, ensure_ascii=False) for b in captured]
    assert len(sent) == 8 and sum(any(extra[c] in b for b in sent) for c in extra) == 3  # the model saw the wording
    rows = {r["case_id"]: r for r in report["per_case"]}
    for cid in extra:
        assert rows[cid]["priority"] != "P1" and rows[cid]["review_required"], cid
    assert report["soft_findings_by_rule"] == {"V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL": 3}
    assert report["unsupported_urgency_escalations"] == [] and report["unflagged_important_misses"] == []
    assert report["pilot_gates_passed"] and report["accounting"]["contract_valid"] == 8


# ===================================================================== confirm/check requests vs action deadlines
DL = "deadline_today_or_past"
VERIFY_BLOCKED = [  # (body, deadline/fact field, value, fact key)
    ("Pouvez-vous confirmer que le delai est depasse ?", "deadline",
     {"today_or_past": True, "text": "Pouvez-vous confirmer que le delai est depasse"}, DL),
    # keyword quoted from inside the confirmation question: the surrounding sentence still decides
    ("Pouvez-vous confirmer que le delai est depasse ?", "deadline", {"today_or_past": True, "text": "depasse"}, DL),
    ("Pourriez-vous verifier que le rapport est attendu aujourd'hui ?", "deadline",
     {"today_or_past": True, "text": "le rapport est attendu aujourd'hui"}, DL),
    ("Pouvez-vous verifier si le rapport est du aujourd'hui ?", "deadline", {"today_or_past": True, "text": "aujourd'hui"},
     DL),
    ("Merci de nous confirmer que le delai est depasse.", "deadline",
     {"today_or_past": True, "text": "le delai est depasse"}, DL),
    ("Est-ce que le rapport est attendu aujourd'hui ?", "deadline", {"today_or_past": True, "text": "aujourd'hui"}, DL),
    # not clearly an action deadline (verb outside the allow-list): abstain
    ("Pouvez-vous regarder le dossier aujourd'hui ?", "deadline", {"today_or_past": True, "text": "aujourd'hui"}, DL),
    # same confirm/check wording on a fact path
    ("Merci de confirmer que le vehicule est immobilise.", IMM, {"value": True, "quote": "le vehicule est immobilise"},
     IMM),
]


@pytest.mark.parametrize("body,field,value,fact", VERIFY_BLOCKED)
def test_confirm_or_check_requests_never_establish_p1(body, field, value, fact):
    rec, soft = _record(body, field, value)
    item = rec["facts"][fact]
    assert item["quote_status"] == "CURRENT_BODY" and item["support"] == "ambiguous"
    assert item["predicted"] is True and item["confirmed"] is None  # the model's claim stays visible, uncertain
    assert any(s.startswith("V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL:") for s in soft)
    assert rec["priority"]["level"] == "P2" and rec["priority"]["basis"] == ["action_required_without_verified_p1_signal"]
    assert rec["review"]["required"] and "URGENCY_UNVERIFIED" in rec["review"]["reasons"]


ACTION_DEADLINES = [
    ("Pouvez-vous valider le devis aujourd'hui ?", "aujourd'hui"),
    ("Pourriez-vous nous transmettre le rapport aujourd'hui ?", "aujourd'hui"),
    ("Merci de nous transmettre le rapport aujourd'hui.", "aujourd'hui"),
    ("Pouvez-vous nous l'envoyer aujourd'hui ?", "aujourd'hui"),
]


@pytest.mark.parametrize("body,text", ACTION_DEADLINES)
def test_action_deadline_requests_keep_the_existing_priority_behaviour(body, text):
    rec, soft = _record(body, "deadline", {"today_or_past": True, "text": text})
    assert rec["facts"][DL]["support"] == "supported" and rec["facts"][DL]["confirmed"] is True and soft == []
    assert rec["priority"]["level"] == "P1" and rec["priority"]["basis"] == [f"supported:{DL}"]
    assert not rec["review"]["required"]


def test_sender_confirmation_is_not_a_check_request():
    rec, soft = _record("Je vous confirme que le vehicule est immobilise.", IMM,
                        {"value": True, "quote": "le vehicule est immobilise"})
    assert rec["facts"][IMM]["confirmed"] is True and soft == [] and rec["priority"]["level"] == "P1"


def test_confirmation_question_through_the_mocked_pilot(tmp_path, monkeypatch):
    """Codex reproduction on the pilot path: EVAL2-01 (expected P1) gets a fictional confirmation question in memory
    and the model cites it as a today-or-past deadline. The unsupported P1 must be withheld and routed to review."""
    from mailflow_benchmark.gemini.execution import VerifiedDataset
    real_cases = VerifiedDataset.cases
    sentence = "Pouvez-vous confirmer que le delai est depasse ?"

    def amended(self):
        cases = real_cases(self)
        for case in cases:
            if case["case_id"] == "EVAL2-01":
                case["input"]["current_body"] += "\n" + sentence
        return cases

    monkeypatch.setattr(VerifiedDataset, "cases", amended)
    report, captured, _ = v1.mock_run(tmp_path, respond=_respond({"EVAL2-01": lambda o: o.update(
        deadline={"today_or_past": True, "text": "Pouvez-vous confirmer que le delai est depasse"})}))
    assert len(captured) == 8 and sum(sentence in json.dumps(b, ensure_ascii=False) for b in captured) == 1
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-01")
    assert row["priority"] == "P2" and row["priority_basis"] == ["action_required_without_verified_p1_signal"]
    assert row["review_required"] and "URGENCY_UNVERIFIED" in row["review_reasons"]
    assert row["soft"] == ["V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL:$.deadline.text"]
    assert report["soft_findings_by_rule"] == {"V1-S-EVIDENCE-NEGATED-OR-CONDITIONAL": 1}
    assert report["priority_distribution"]["P1"] == 2  # the reference run has 3 P1; this one is withheld
    assert report["unsupported_urgency_escalations"] == [] and report["unflagged_important_misses"] == []
    assert report["pilot_gates_passed"] and report["accounting"]["contract_valid"] == 8


# ===================================================================== full 40-case regression profile
def test_pilot_profile_is_unchanged_and_eval2_profile_differs_only_where_pinned():
    pilot, full = v1.profile_globals("pilot-8"), v1.profile_globals("eval2-40")
    assert pilot["BINDING"]["case_ids"] == ["EVAL2-01", "EVAL2-04", "EVAL2-08", "EVAL2-10", "EVAL2-12", "EVAL2-15",
                                            "EVAL2-17", "EVAL2-34"]
    assert pilot["CONFIRMATION"] == "RUN P45-V1-PILOT-8: 8 REQUESTS TO gemini-3.5-flash-lite"
    assert (pilot["BINDING"]["max_requests"], pilot["BINDING"]["ceiling_usd"]) == (8, 0.25)
    assert full["BINDING"]["case_ids"] == [c["case_id"] for c in json.loads(v1.DATASET.read_text("utf-8"))["cases"]]
    assert (full["EXPERIMENT_ID"], full["MAX_REQUESTS"], full["CEILING_USD"]) == ("P45-V1-EVAL2-40", 40, 1.0)
    assert full["CONFIRMATION"] == "RUN P45-V1-EVAL2-40: 40 REQUESTS TO gemini-3.5-flash-lite"
    differing = {k for k in pilot["BINDING"] if pilot["BINDING"][k] != full["BINDING"][k]}
    assert differing == {"mode", "max_requests", "case_ids", "ceiling_usd"}  # same prompt, schema, model, pacing, date


def test_eval2_40_plan_and_mocked_run(tmp_path, monkeypatch):
    _use_profile(monkeypatch, "eval2-40")
    plan, config = v1.load_plan()
    assert plan["experiment_id"] == "P45-V1-EVAL2-40" and config.max_retries == 0
    report, captured, pauses = v1.mock_run(tmp_path)
    assert len(captured) == 40 and [r["case_id"] for r in report["per_case"]] == list(v1.PILOT_CASES)
    assert not any(v1.payload_findings(b) for b in captured) and all(b["store"] is False for b in captured)
    assert len(pauses) == 39 and min(pauses) >= 5.1 - 2.4 - 1e-9  # 5.1 s between request starts (mock latency 2.4 s)
    assert report["accounting"]["requests_sent"] == 40 and report["accounting"]["contract_valid"] == 40
    assert set(report["pilot_gates"]) >= {"contract_valid_at_least_35_of_40", "primary_correct_at_least_35_of_40"}
    assert report["pilot_gates_passed"] and report["pacing_plan"]["worst_case_total_usd"] <= v1.CEILING_USD


@pytest.mark.parametrize("auth_profile,run_profile", [("pilot-8", "eval2-40"), ("eval2-40", "pilot-8")])
def test_an_authorisation_only_works_for_its_own_profile(tmp_path, monkeypatch, auth_profile, run_profile):
    _use_profile(monkeypatch, auth_profile)
    auth, ledger, sent = _live_env(tmp_path, monkeypatch)
    _use_profile(monkeypatch, run_profile)
    with pytest.raises(v1.V1Refused):
        v1.run_live(auth, ledger, v1.CONFIRMATION)
    assert sent == [] and not ledger.exists()


def test_eval2_40_live_entry_point_with_mocked_http(tmp_path, monkeypatch):
    _use_profile(monkeypatch, "eval2-40")
    auth, ledger, sent = _live_env(tmp_path, monkeypatch)
    with pytest.raises(v1.V1Refused, match="confirmation"):
        v1.run_live(auth, ledger, "RUN P45-V1-PILOT-8: 8 REQUESTS TO gemini-3.5-flash-lite")
    report = v1.run_live(auth, ledger, v1.CONFIRMATION)
    assert len(sent) == 40 and inspect_ledger(ledger)["event_counts"]["reserve"] == 40
    assert (ledger.parent / "V1_EVAL2_LIVE_REPORT.json").exists() and report["accounting"]["requests_sent"] == 40
    with pytest.raises(v1.V1Refused):  # single use
        v1.run_live(auth, ledger, v1.CONFIRMATION)


# ===================================================================== evaluation corrections
def test_macro_f1_counts_a_false_positive_only_category_as_zero(tmp_path):
    """Pilot finding: CAT_DOCS_BASE predicted on EVAL2-08 with zero support used to be dropped from macro F1."""
    report, _, _ = v1.mock_run(tmp_path, respond=_respond({
        "EVAL2-08": lambda o: o.update(category_ids=o["category_ids"] + ["CAT_DOCS_BASE"])}))
    cats = report["categories"]
    assert cats["per_category"]["CAT_DOCS_BASE"]["support"] == 0 and cats["per_category"]["CAT_DOCS_BASE"]["f1"] is None
    k = len(cats["per_category"])
    assert cats["macro_f1_expected_labels_only"] == 1.0 and cats["macro_f1"] == pytest.approx((k - 1) / k)


def test_null_facts_are_not_counted_as_false_and_are_reported_separately(tmp_path):
    """Pilot finding: null (unknown) where the label is false stays an exact-match miss; the breakdown shows why."""
    report, _, _ = v1.mock_run(tmp_path, respond=_respond({
        cid: (lambda o: o.update(vehicle_immobilised={"value": None, "quote": None}))
        for cid in v1.PILOT_CASES if cid != "EVAL2-15"}))
    fact = report["facts"]["vehicle_immobilised"]
    assert fact["end_to_end_accuracy"] == 1 / 8  # unchanged official measure: null != false
    assert fact["predicted_values"] == {"true": 1, "false": 0, "null": 7, "invalid": 0}
    assert fact["expected_false_predicted_null"] == 7 and fact["expected_true_predicted_null"] == 0
    assert fact["true_detection"] == {"true_positive": 1, "false_positive": 0, "false_negative": 0,
                                      "precision": 1.0, "recall": 1.0, "f1": 1.0}
    row = next(r for r in report["per_case"] if r["case_id"] == "EVAL2-04")
    assert row["facts"]["vehicle_immobilised"] == {"expected": False, "predicted": None, "confirmed": None,
                                                   "support": "not_applicable"}
    assert set(report["pilot_gates"]) >= {"contract_valid_at_least_7_of_8", "primary_correct_at_least_7_of_8"}
