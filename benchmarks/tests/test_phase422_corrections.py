"""Phase 4.2.2 regression tests for the Codex Phase 4.2.1 review findings (fictional data only).

Passing these tests shows that the listed escape forms, error paths and entry points behave as
described; it does not show that every encoding of a secret is detected.
"""
import json
import re
import logging
import sys
import traceback
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

import mailflow_benchmark.runner_v2 as runner_v2
from mailflow_benchmark import cli
from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.config import Settings
from mailflow_benchmark.dataset import DatasetValidationError, load_dataset
from mailflow_benchmark.ollama import OllamaClient
from mailflow_benchmark.payload_export import export_payloads
from mailflow_benchmark.request_gate import gate_request
from mailflow_benchmark.runner import run as run_v1
from mailflow_benchmark.runner_v2 import run_variant
from mailflow_benchmark.security_candidate import REDACTED, scan_outbound_text, screen_authentication
from mailflow_benchmark.synthetic_boundary import (
    REGISTRY_PATH, REVIEWED_SCOPES, RegistryError, SyntheticRegistry, UnregisteredDatasetError,
)

BENCH = Path(__file__).resolve().parents[1]
# Reviewed registrations: every (digest, kind, entry point) combination (Phase 4.2.2 closure).
# Adding or widening a registration means editing the registry file, REVIEWED_SCOPES in
# synthetic_boundary.py AND this set, together; the tests below require all three to agree.
_EMAILS = "248715573941f39c9007e15fbcee110ef14a768d8135ab170ccaa1beca241d72"  # data/synthetic_emails.json
_CHALLENGE = "e799aaad692fa67d0e606d4350aca537da5a530ac74cdca89e97502b155d093e"  # data/development_challenge.json
_PHASE31 = "1b4e4d415e6d9ec7307d457b48664eaed93dd72dcccf2740d9199219409779ef"  # data/phase31_synthetic.json
_SMOKE = "81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4"  # data/phase4_5_1/smoke_case.json
_EVAL2 = "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d"  # data/phase4_5_1/eval2_facts_dataset.json
PINNED_REGISTRY_SCOPES = {
    (_EMAILS, "original", "runner_v1"), (_EMAILS, "original", "runner_v2_legacy"),
    (_EMAILS, "original", "runner_v2_candidate"),
    (_CHALLENGE, "challenge", "runner_v2_legacy"), (_CHALLENGE, "challenge", "runner_v2_candidate"),
    (_PHASE31, "synthetic", "runner_v2_candidate"),
    (_SMOKE, "facts", "gemini_harness"),  # Phase 4.5.2 proposal: Stage 1 smoke only
    (_EVAL2, "facts", "gemini_harness"),  # Stage 2 proposal: EVAL2 accuracy benchmark only
}
PINNED_REGISTRY_DIGESTS = {digest for digest, _, _ in PINNED_REGISTRY_SCOPES}


def mail(body="", *, subject="Suivi", quoted="", attachment=""):
    return {"sender": "test@exemple.invalid", "subject": subject, "body": body,
            "quoted_history": quoted, "attachment_name": attachment}


# --- 1. Literal escape sequences (Codex High) ---------------------------------------------------
# Python "\\u005f" is the six characters \u005f typed into the email text.
ESCAPED_CREDENTIALS = [
    ("codex_unicode_key", mail("api\\u005fkey=abc123 Merci de traiter le devis D700401."), "abc123"),
    ("codex_unicode_cue", mail("Votre code de v\\u00e9rification : 654321. Merci de traiter le devis D700402."),
     "654321"),
    ("uppercase_hex", mail("Votre code de v\\u00E9rification : 771204. Merci de traiter le devis D700403."), "771204"),
    ("double_backslash", mail("api\\\\u005fkey=nest01 Merci de traiter le devis D700404."), "nest01"),
    ("escaped_backslash", mail("api\\u005cu005fkey=nest02 Merci de traiter le devis D700405."), "nest02"),
    ("three_levels", mail("api\\u005cu005cu005fkey=nest05 Merci de traiter le devis D700406."), "nest05"),
    ("html_then_unicode", mail("api&#92;u005fkey=nest03 Merci de traiter le devis D700407."), "nest03"),
    ("unicode_then_html", mail("api\\u0026#95;key=nest06 Merci de traiter le devis D700408."), "nest06"),
    ("hex_escape", mail("api\\x5fkey=hexx04 Merci de traiter le devis D700409."), "hexx04"),
    ("long_escape", mail("api\\U0000005fkey=long07 Merci de traiter le devis D700410."), "long07"),
    ("escaped_letters", mail("\\u0061\\u0070\\u0069_key=lett08 Merci de traiter le devis D700411."), "lett08"),
    ("escaped_separator", mail("api_key\\u003dsep09 Merci de traiter le devis D700412."), "sep09"),
    ("in_subject", mail("Merci de traiter le devis D700413.", subject="api\\u005fkey=subj10"), "subj10"),
    ("in_quoted_history", mail("Merci de traiter le devis D700414.", quoted="> api\\u005fkey=quot11"), "quot11"),
]

HELD_ESCAPES = [
    ("too_deep", mail("api\\u005cu005cu005cu005cu005cu005fkey=deep12 devis D700415."), "nested_encoding"),
    ("surrogate", mail("Merci \\ud800 de traiter le devis D700416."), "invalid_escape_sequence"),
    ("named_escape", mail("api\\N{LOW LINE}key=name13 devis D700417."), "unsupported_escape_sequence"),
    ("octal_escape", mail("api\\137key=octa14 devis D700418."), "unsupported_escape_sequence"),
    ("escaped_bidi", mail("Merci de traiter le devis D700419 \\u202ecode 482913."), "suspicious_control_characters"),
    ("escaped_zero_width", mail("Code de connexion : 48\\u200b2913. Devis D700420."), "obfuscated_token"),
]


@pytest.mark.parametrize("case_id,message,secret", ESCAPED_CREDENTIALS, ids=[c[0] for c in ESCAPED_CREDENTIALS])
def test_escaped_credentials_are_decoded_and_redacted_before_the_request(case_id, message, secret):
    gated = gate_request(Catalog(), message, "simplified_schema", "chat")
    assert gated.allowed and gated.screen.route == "redact", (case_id, gated.screen.matched_rules)
    assert secret not in gated.user and REDACTED in gated.user


@pytest.mark.parametrize("case_id,message,rule", HELD_ESCAPES, ids=[c[0] for c in HELD_ESCAPES])
def test_ambiguous_escapes_are_held_without_inference(case_id, message, rule):
    gated = gate_request(Catalog(), message, "simplified_schema", "chat")
    assert not gated.allowed and gated.screen.route == "review"
    assert rule in gated.screen.matched_rules, (case_id, gated.screen.matched_rules)


def test_ordinary_backslashes_pass_unchanged():
    message = mail("Rapport enregistré sous C:\\Users\\expert\\dossiers\\D700421\\rapport.pdf ; devis D700421.")
    result = screen_authentication(message)
    assert result.route == "pass" and result.email == message


def test_outbound_scan_decodes_literal_escapes_left_in_serialized_text():
    assert scan_outbound_text('Courriel: {"body":"api\\\\u005fkey=abc123"}')
    assert scan_outbound_text('Courriel: {"body":"api\\\\N{LOW LINE}key=x"}')
    assert scan_outbound_text('Courriel: {"body":"Rapport C:\\\\Users\\\\expert"}') == []


# --- shared mocked transport ----------------------------------------------------------------------
def _case(n, email, *, prefix="CHAL-P422", split="development", category="CAT_DEVIS", case_id=None):
    return {"id": case_id or f"{prefix}-{n:03d}", "scenario_id": f"{prefix}-{n:03d}", "split": split,
            "annotation_status": "synthetic_provisional", "email": email,
            "expected": {"primary_category_id": category, "category_ids": [category], "priority": "P2",
                         "business_action_required": True, "requires_review": True}}


def _challenge(emails):
    return {"provenance": "Original synthetic development challenge; provisional",
            "cases": [_case(n, e) for n, e in enumerate(emails)]}


def _original(emails, **bad):
    cases = [_case(n, e, prefix="DEV", split="development" if n < 40 else "test") for n, e in enumerate(emails)]
    cases[5].update(bad.get("case5", {}))
    return {"provenance": "Original synthetic examples; provisional, not independently validated", "cases": cases}


class Transport:
    """Mock Ollama; records every HTTP request (including /api/tags and /api/ps)."""

    def __init__(self):
        self.requests, self.inference = [], []

    def __call__(self, request):
        self.requests.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:14b", "digest": "fake"},
                                                        {"name": "qwen2.5:7b", "digest": "fake7"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        self.inference.append(request.content)
        content = json.dumps({"category_ids": ["CAT_DEVIS"], "priority": "P2", "business_action_required": True,
                              "requires_review": False, "reason_fr": "Demande métier fictive."})
        return httpx.Response(200, json={"message": {"content": content}, "response": content, "done": True,
                                         "done_reason": "stop", "prompt_eval_count": 300, "eval_count": 30,
                                         "total_duration": 100000000, "load_duration": 0})

    def client(self):
        client = OllamaClient("http://127.0.0.1:11435", 5, 0)
        client.http.close()
        client.http = httpx.Client(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(self))
        return client

    def views(self, skip=0):
        out = []
        for body in self.inference[skip:]:
            text = body.decode("utf-8")
            payload = json.loads(text)
            out += [text, json.dumps(payload, ensure_ascii=False)]
            out += [m["content"] for m in payload.get("messages", [])]
        return "\n".join(out)


SETTINGS = replace(Settings(), models=("qwen2.5:14b",), keep_alive="10s", retries=0)


def test_escapes_end_to_end_requests_export_and_artifacts(tmp_path, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    allowed = [c[1] for c in ESCAPED_CREDENTIALS]
    held = [c[1] for c in HELD_ESCAPES]
    dataset = tmp_path / "escapes.json"
    dataset.write_text(json.dumps(_challenge(allowed + held), ensure_ascii=False), encoding="utf-8")
    transport = Transport()
    client = transport.client()
    try:
        run = run_variant("development", replace(SETTINGS, dataset=dataset), "simplified_schema", transport="chat",
                          dataset_kind="challenge", client=client, candidate_phase31=True,
                          checkpoint=tmp_path / "progress.json",
                          registry=SyntheticRegistry.for_test_fixture(dataset, "challenge"))
    finally:
        client.http.close()
    export_payloads(run, dataset, tmp_path / "payloads")
    out, err = capsys.readouterr()
    items = {x["case_id"]: x for x in run["models"][0]["predictions"]}
    assert all(items[f"CHAL-P422-{n:03d}"]["status"] == "valid" for n in range(len(allowed)))
    assert all(items[f"CHAL-P422-{n:03d}"]["status"] == "security_review"
               for n in range(len(allowed), len(allowed) + len(held)))
    assert len(transport.inference) == 1 + len(allowed)  # warm-up + allowed only; held send nothing
    secrets = [c[2] for c in ESCAPED_CREDENTIALS] + ["deep12", "name13", "octa14"]
    surfaces = {
        "serialized requests": transport.views(skip=1),
        "prompts.jsonl": (tmp_path / "payloads" / "prompts.jsonl").read_text(encoding="utf-8"),
        "checkpoint": (tmp_path / "progress.json").read_text(encoding="utf-8"),
        "run result": json.dumps(run, ensure_ascii=False),
        "console": out + err, "logs": caplog.text,
    }
    for name, text in surfaces.items():
        for secret in secrets:
            assert secret not in text, (name, secret)
    for n in range(len(allowed)):
        assert f"D7004{n + 1:02d}" in surfaces["serialized requests"]  # business text survives
    records = [json.loads(line) for line in surfaces["prompts.jsonl"].splitlines()]
    assert [r["request_payload"] for r in records if not r["inference_bypassed"]] == [
        json.loads(body) for body in transport.inference]


# --- 2. Content-free dataset validation (Codex Medium) -------------------------------------------
ID_SECRET = "ZZ77Q9"
SIXTY = [mail(f"Merci de traiter le devis D7005{n:02d}.") for n in range(60)]
BAD_ORIGINALS = [
    ("code_shaped_id_bad_category", {"case5": {"id": f"DEV-{ID_SECRET}",
                                               "expected": _case(0, mail(), category="CAT_INCONNUE")["expected"]}}),
    ("free_text_id", {"case5": {"id": f"api_key={ID_SECRET}"}}),
    ("free_text_scenario", {"case5": {"scenario_id": f"secret {ID_SECRET}"}}),
    ("bad_priority", {"case5": {"id": f"DEV-{ID_SECRET}", "expected": {
        **_case(0, mail())["expected"], "priority": f"P{ID_SECRET}"}}}),
    ("empty_email", {"case5": {"id": f"DEV-{ID_SECRET}", "email": mail("", subject="")}}),
    ("scenario_leak", {"case5": {"id": f"DEV-{ID_SECRET}", "scenario_id": "DEV-045"}}),
]


@pytest.mark.parametrize("name,bad", BAD_ORIGINALS, ids=[b[0] for b in BAD_ORIGINALS])
def test_dataset_errors_after_validation_are_content_free(tmp_path, name, bad):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(_original(SIXTY, **bad)), encoding="utf-8")
    with pytest.raises(DatasetValidationError) as info:
        load_dataset(path, Catalog())
    assert ID_SECRET not in "".join(traceback.format_exception(info.value))
    assert re.search(r"case\[\d+\]", str(info.value))  # located by position only


@pytest.mark.parametrize("raw", [b'{"cases": [ZZ77Q9', "{\"x\": \"\xe9ZZ77Q9\"".encode("latin-1"), b'["ZZ77Q9"]'],
                         ids=["truncated_json", "invalid_utf8", "non_object_root"])
def test_unparseable_dataset_bytes_are_content_free(tmp_path, raw):
    path = tmp_path / "bad.json"
    path.write_bytes(raw)
    with pytest.raises(DatasetValidationError) as info:
        load_dataset(path, Catalog())
    assert ID_SECRET not in "".join(traceback.format_exception(info.value))


def test_registered_bad_dataset_through_runner_leaks_nothing(tmp_path, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(_original(SIXTY, **BAD_ORIGINALS[0][1])), encoding="utf-8")
    transport = Transport()
    client = transport.client()
    progress = tmp_path / "progress.json"
    try:
        with pytest.raises(DatasetValidationError) as info:
            run_variant("development", replace(SETTINGS, dataset=path), "simplified_schema", transport="chat",
                        client=client, checkpoint=progress,
                        registry=SyntheticRegistry.for_test_fixture(path, "original"))
    finally:
        client.http.close()
    out, err = capsys.readouterr()
    assert transport.requests == []
    assert not progress.exists()
    for text in ("".join(traceback.format_exception(info.value)), out + err, caplog.text):
        assert ID_SECRET not in text


def test_export_record_with_unknown_case_fails_by_position(tmp_path):
    run = json.loads((BENCH / "reports/phase3_1/synthetic/run.json").read_text(encoding="utf-8"))
    run["models"][0]["predictions"][2]["case_id"] = f"api_key={ID_SECRET}"
    with pytest.raises(ValueError) as info:
        export_payloads(run, BENCH / "data/phase31_synthetic.json", tmp_path)
    assert ID_SECRET not in "".join(traceback.format_exception(info.value))
    assert "record 2" in str(info.value)


# --- 3. Synthetic-only boundary (Codex High architectural) ---------------------------------------
def test_registry_holds_exactly_the_reviewed_datasets():
    registry = SyntheticRegistry.load()
    assert set(registry.entries) == PINNED_REGISTRY_DIGESTS
    assert registry.scopes() == PINNED_REGISTRY_SCOPES == REVIEWED_SCOPES
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    for entry in data["datasets"]:
        assert (BENCH.parent / entry["file"]).exists()
        assert all(entry[k] for k in ("synthetic_basis", "registered_on", "registered_in", "review_status"))


def test_every_historical_run_is_still_permitted_by_the_registry():
    """Reproducibility: each stored run's dataset, kind and entry point is registered."""
    registry = SyntheticRegistry.load()
    datasets = {e.sha256: e for e in registry.entries.values()}
    for run_file in (BENCH / "reports").rglob("run.json"):
        run = json.loads(run_file.read_text(encoding="utf-8"))
        kind = run.get("dataset_kind") or "original"
        if kind == "combined_development":  # assembled offline from two registered runs, never sent
            continue
        entry = datasets.get(run["dataset_hash"])
        assert entry is not None, run_file
        point = ("runner_v1" if "variant" not in run else
                 "runner_v2_candidate" if run.get("candidate_phase31") else "runner_v2_legacy")
        assert kind in entry.dataset_kinds and point in entry.entry_points, (run_file, kind, point)


def _arbitrary(tmp_path, kind="challenge"):
    path = tmp_path / "arbitrary.json"
    body = [mail("api_key: LEG4cy9 Merci de traiter le devis D700430.")]
    path.write_text(json.dumps(_challenge(body) if kind == "challenge" else _original(body * 60)), encoding="utf-8")
    return path


@pytest.mark.parametrize("candidate", [False, True], ids=["legacy", "candidate"])
def test_runner_v2_refuses_unregistered_data_before_any_request(tmp_path, candidate):
    path = _arbitrary(tmp_path)
    transport = Transport()
    client = transport.client()
    try:
        with pytest.raises(UnregisteredDatasetError) as info:
            run_variant("development", replace(SETTINGS, dataset=path), "simplified_schema", transport="chat",
                        dataset_kind="challenge", client=client, candidate_phase31=candidate,
                        checkpoint=tmp_path / "p.json")
    finally:
        client.http.close()
    assert transport.requests == [] and not (tmp_path / "p.json").exists()
    assert "LEG4cy9" not in "".join(traceback.format_exception(info.value))


def test_runner_v1_refuses_unregistered_data_before_any_request(tmp_path):
    path = _arbitrary(tmp_path, kind="original")
    transport = Transport()
    client = transport.client()
    try:
        with pytest.raises(UnregisteredDatasetError):
            run_v1("smoke", replace(Settings(), models=("qwen2.5:7b",), dataset=path), client)
    finally:
        client.http.close()
    assert transport.requests == []


def test_cli_dataset_path_refused_with_content_free_message(tmp_path, monkeypatch, capsys):
    path = _arbitrary(tmp_path)
    transport = Transport()
    monkeypatch.setattr(runner_v2, "OllamaClient", lambda *a, **k: transport.client())
    monkeypatch.setattr(sys, "argv", ["mailflow-benchmark", "run-live", "--mode", "development",
                                      "--variant", "simplified_schema", "--dataset-kind", "challenge",
                                      "--dataset-path", str(path), "--output-dir", str(tmp_path / "out")])
    with pytest.raises(SystemExit) as info:
        cli.main()
    out, err = capsys.readouterr()
    assert info.value.code == 2 and "Refused" in err and "not registered" in err
    assert "LEG4cy9" not in out + err and transport.requests == []


def test_self_declared_label_copy_or_wrong_scope_is_refused(tmp_path):
    registry = SyntheticRegistry.load()
    original = (BENCH / "data/development_challenge.json").read_bytes()
    copy = tmp_path / "copy.json"
    copy.write_bytes(original)
    registry.read(copy, dataset_kind="challenge", entry_point="runner_v2_legacy")  # same bytes: allowed
    copy.write_bytes(original.replace(b"CHAL-001", b"CHAL-901", 1))  # one changed byte sequence
    with pytest.raises(UnregisteredDatasetError):
        registry.read(copy, dataset_kind="challenge", entry_point="runner_v2_legacy")
    with pytest.raises(UnregisteredDatasetError):  # registered file, wrong kind
        registry.read(BENCH / "data/development_challenge.json", dataset_kind="synthetic",
                      entry_point="runner_v2_candidate")
    with pytest.raises(UnregisteredDatasetError):  # registered file, entry point never used historically
        registry.read(BENCH / "data/phase31_synthetic.json", dataset_kind="synthetic",
                      entry_point="runner_v2_legacy")


def test_registered_default_dataset_still_runs_in_legacy_mode():
    transport = Transport()
    client = transport.client()
    try:
        result = run_variant("smoke", replace(Settings(), models=("qwen2.5:7b",), retries=0),
                             "simplified_schema", transport="chat", client=client)
    finally:
        client.http.close()
    assert result["models"][0]["status"] == "completed" and len(transport.inference) == 4


def test_malformed_registry_is_rejected(tmp_path):
    bad = tmp_path / "registry.json"
    bad.write_text(json.dumps({"datasets": [{"sha256": "0" * 64, "file": "x"}]}), encoding="utf-8")
    with pytest.raises(RegistryError):
        SyntheticRegistry.load(bad)
