"""Phase 4.2.2 closure: Codex findings on decoded control characters and registry scope (fictional data).

Passing these tests shows the listed control characters are held and registry scope changes are
refused; it does not show that every non-printing or encoded form of a secret is detected.
"""
import json
import logging
from dataclasses import replace

import httpx
import pytest

from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.config import Settings
from mailflow_benchmark.ollama import OllamaClient
from mailflow_benchmark.payload_export import export_payloads
from mailflow_benchmark.request_gate import gate_request
from mailflow_benchmark.runner_v2 import run_variant
from mailflow_benchmark.security_candidate import scan_outbound_text, screen_authentication
from mailflow_benchmark.synthetic_boundary import REGISTRY_PATH, RegistryError, SyntheticRegistry


def mail(body):
    return {"sender": "test@exemple.invalid", "subject": "Suivi", "body": body,
            "quoted_history": "", "attachment_name": ""}


# Codex's exact fictional cases first; Python "\\u0000" is the six characters \u0000 in the text.
CONTROL_CASES = [
    ("codex_escaped_nul", mail("api_key\\u0000=abc123 Merci de traiter le devis D700601."), "abc123"),
    ("codex_escaped_backspace", mail("api_key\\u0008=abc456 Merci de traiter le devis D700602."), "abc456"),
    ("escaped_bell", mail("api_key\\u0007=abc457 Merci de traiter le devis D700603."), "abc457"),
    ("escaped_escape_char", mail("api_key\\x1b=abc789 Merci de traiter le devis D700604."), "abc789"),
    ("escaped_vertical_tab", mail("api_key\\u000b=abd001 Merci de traiter le devis D700605."), "abd001"),
    ("escaped_form_feed", mail("api_key\\u000c=abd002 Merci de traiter le devis D700606."), "abd002"),
    ("escaped_delete", mail("api_key\\u007f=abd345 Merci de traiter le devis D700607."), "abd345"),
    ("escaped_c1_control", mail("api_key\\u0085=abd012 Merci de traiter le devis D700608."), "abd012"),
    ("double_escaped_nul", mail("api_key\\u005cu0000=abd003 Merci de traiter le devis D700609."), "abd003"),
    ("html_nul_reference", mail("api_key&#0;=abd004 Merci de traiter le devis D700610."), "abd004"),
    ("raw_nul", mail("api_key\x00=abd678 Merci de traiter le devis D700611."), "abd678"),
    ("raw_backspace", mail("api_key\x08=abd679 Merci de traiter le devis D700612."), "abd679"),
]


@pytest.mark.parametrize("case_id,message,secret", CONTROL_CASES, ids=[c[0] for c in CONTROL_CASES])
def test_control_characters_hold_the_message_before_any_prompt(case_id, message, secret):
    result = screen_authentication(message)
    gated = gate_request(Catalog(), message, "simplified_schema", "chat")
    assert result.route == "review" and not gated.allowed and gated.user is None, (case_id, result.matched_rules)


def test_supported_formatting_is_preserved():
    message = mail("Merci de traiter\tle devis D700613.\r\nCordialement,\nGarage Exemple")
    result = screen_authentication(message)
    gated = gate_request(Catalog(), message, "simplified_schema", "chat")
    assert result.route == "pass" and result.email == message and gated.allowed


def test_outbound_scan_holds_controls_in_serialized_text():
    assert "control_characters:request" in scan_outbound_text('Courriel: {"body":"api_key\\u0000=abc123"}')
    assert scan_outbound_text('Courriel: {"body":"ligne 1\\nligne 2\\tfin"}') == []


def test_held_controls_never_reach_provider_or_export(tmp_path, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    allowed = mail("Merci de traiter le devis D700614.")
    messages = [c[1] for c in CONTROL_CASES] + [allowed]
    dataset = tmp_path / "controls.json"
    dataset.write_text(json.dumps({
        "provenance": "Original synthetic development challenge; provisional",
        "cases": [{"id": f"CHAL-K422-{n:03d}", "scenario_id": f"CHAL-K422-{n:03d}", "split": "development",
                   "annotation_status": "synthetic_provisional", "email": m,
                   "expected": {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS"], "priority": "P2",
                                "business_action_required": True, "requires_review": True}}
                  for n, m in enumerate(messages)]}, ensure_ascii=False), encoding="utf-8")
    bodies = []

    def handle(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:14b", "digest": "fake"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        bodies.append(request.content)
        content = json.dumps({"category_ids": ["CAT_DEVIS"], "priority": "P2", "business_action_required": True,
                              "requires_review": False, "reason_fr": "Demande métier fictive."})
        return httpx.Response(200, json={"message": {"content": content}, "done": True, "done_reason": "stop",
                                         "prompt_eval_count": 300, "eval_count": 30,
                                         "total_duration": 100000000, "load_duration": 0})

    client = OllamaClient("http://127.0.0.1:11435", 5, 0)
    client.http.close()
    client.http = httpx.Client(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(handle))
    try:
        run = run_variant("development", replace(Settings(), models=("qwen2.5:14b",), dataset=dataset,
                                                 keep_alive="10s", retries=0),
                          "simplified_schema", transport="chat", dataset_kind="challenge", client=client,
                          candidate_phase31=True, checkpoint=tmp_path / "progress.json",
                          registry=SyntheticRegistry.for_test_fixture(dataset, "challenge"))
    finally:
        client.http.close()
    export_payloads(run, dataset, tmp_path / "payloads")
    out, err = capsys.readouterr()
    items = run["models"][0]["predictions"]
    assert [x["status"] for x in items] == ["security_review"] * len(CONTROL_CASES) + ["valid"]
    assert len(bodies) == 2  # warm-up + the one allowed message; held messages send nothing
    surfaces = [b.decode("utf-8") for b in bodies] + [json.dumps(json.loads(b), ensure_ascii=False) for b in bodies]
    surfaces += [(tmp_path / "payloads" / "prompts.jsonl").read_text(encoding="utf-8"),
                 (tmp_path / "progress.json").read_text(encoding="utf-8"), out + err, caplog.text]
    text = "\n".join(surfaces)
    for _, _, secret in CONTROL_CASES:
        assert secret not in text, secret
    records = [json.loads(line) for line in surfaces[-4].splitlines()]
    assert sum(not r["inference_bypassed"] for r in records) == 2


# --- registry scope (Codex Low) ------------------------------------------------------------------
def _registry_variant(tmp_path, mutate):
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    mutate(data["datasets"])
    path = tmp_path / "registry.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.mark.parametrize("mutate", [
    lambda d: d[2].update(entry_points=["runner_v2_candidate", "runner_v2_legacy"]),  # Codex's case
    lambda d: d[1].update(entry_points=["runner_v1", "runner_v2_legacy", "runner_v2_candidate"]),
    lambda d: d[0].update(dataset_kinds=["original", "challenge"]),
    lambda d: d[2].update(dataset_kinds=["synthetic", "challenge"]),
], ids=["phase31_to_legacy", "challenge_to_v1", "emails_new_kind", "phase31_new_kind"])
def test_scope_expansion_with_unchanged_digests_is_refused(tmp_path, mutate):
    with pytest.raises(RegistryError, match="not in REVIEWED_SCOPES"):
        SyntheticRegistry.load(_registry_variant(tmp_path, mutate))


def test_duplicate_digest_entries_are_refused(tmp_path):
    path = _registry_variant(tmp_path, lambda d: d.append(dict(d[1])))
    with pytest.raises(RegistryError, match="duplicate digest"):
        SyntheticRegistry.load(path)


def test_narrowing_scope_is_allowed_and_provenance_stays_unverified(tmp_path):
    narrowed = SyntheticRegistry.load(_registry_variant(tmp_path, lambda d: d[0].update(entry_points=["runner_v1"])))
    assert len(narrowed.scopes()) == 5  # 4 historical scopes after narrowing + the Phase 4.5.2 smoke scope
    for entry in json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))["datasets"]:
        if entry["file"] == "benchmarks/data/phase4_5_1/smoke_case.json":
            continue  # Phase 4.5.2: reviewed by Codex for the Stage 1 compatibility test only (own fields)
        assert entry["review_status"] == "PENDING_CODEX_REVIEW"
        assert "VERIFIED" not in entry.get("provenance_review", "").replace("NOT_VERIFIED", "")
