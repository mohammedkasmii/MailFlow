"""Phase 4.2.1 regression tests for the Codex Phase 4.2 review findings (fictional data only).

Every secret, key, code and reference below is invented. Passing these tests shows that the
listed patterns are handled; it does not show that unknown secret formats are detected.
"""
import io
import json
import logging
import traceback
from dataclasses import replace

import httpx
import pytest

from mailflow_benchmark import payload_export, request_gate, runner_v2
from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.config import Settings
from mailflow_benchmark.dataset import DatasetValidationError, validate_cases
from mailflow_benchmark.ollama import OllamaClient
from mailflow_benchmark.payload_export import export_payloads
from mailflow_benchmark.request_gate import gate_request
from mailflow_benchmark.runner_v2 import _challenge, run_variant
from mailflow_benchmark.security_candidate import FIELDS, REDACTED, scan_outbound_text, screen_authentication
from mailflow_benchmark.variants import VARIANTS, prompt_for
from mailflow_benchmark.synthetic_boundary import SyntheticRegistry


def mail(body="", *, subject="Suivi", quoted="", sender="test@exemple.invalid", attachment=""):
    return {"sender": sender, "subject": subject, "body": body,
            "quoted_history": quoted, "attachment_name": attachment}


# --- H1: credential screening (Codex High finding 1) --------------------------------------------
# (case id, email, secrets that must not survive, business text that must survive)
CREDENTIAL_CASES = [
    # Codex-reported shapes
    ("short_api_key", mail("api_key: k3Y9x. Merci de traiter le devis D700201."), ["k3Y9x"], ["devis D700201"]),
    ("short_basic", mail("Authorization: Basic YTpi Merci de traiter le devis D700202."), ["YTpi"], ["devis D700202"]),
    ("short_bearer_header", mail("Authorization: Bearer q7Zt2 Merci de traiter le devis D700203."), ["q7Zt2"],
     ["devis D700203"]),
    ("entity_cue_named", mail("Votre code de v&eacute;rification : 914276. Merci de traiter le devis D700204."),
     ["914276"], ["devis D700204"]),
    ("decomposed_accent_cue", mail("Votre code de vérification : 836154. Merci de traiter le devis D700205."),
     ["836154"], ["devis D700205"]),
    ("two_credentials", mail("password=FictLongPass2026, pwd=b7x. Merci de traiter le devis D700206."),
     ["FictLongPass2026", "b7x"], ["devis D700206"]),
    # Variants of the same weaknesses
    ("one_char_api_key", mail("apikey=Q Merci de traiter le devis D700211."), ["apikey=Q"], ["devis D700211"]),
    ("quoted_json_key", mail('Config : {"api_key": "zz9"} Merci de traiter le devis D700212.'), ["zz9"],
     ["devis D700212"]),
    ("x_api_key_header", mail("X-API-Key: p4 Merci de traiter le devis D700213."), ["p4"], ["devis D700213"]),
    ("short_bearer_standalone", mail("Bearer t0k Merci de traiter le devis D700214."), ["t0k"], ["devis D700214"]),
    ("short_basic_padded", mail("Basic YTpi== Merci de traiter le devis D700215."), ["YTpi=="], ["devis D700215"]),
    ("entity_cue_numeric", mail("Votre code de v&#233;rification : 520731. Merci de traiter le devis D700216."),
     ["520731"], ["devis D700216"]),
    ("entity_cue_hex", mail("Votre code de s&#xE9;curit&#xE9; : 640152. Merci de traiter le devis D700217."),
     ["640152"], ["devis D700217"]),
    ("entity_cue_double_encoded", mail("Votre code de v&amp;eacute;rification : 731846. "
                                       "Merci de traiter le devis D700218."), ["731846"], ["devis D700218"]),
    ("decomposed_everywhere", mail("Votre mot de passe à usage unique : 9z8y. "
                                   "Merci de valider le devis D700219."), ["9z8y"], ["valider le devis D700219"]),
    ("short_cue_value", mail("Code de connexion : 42. Merci de traiter le devis D700220."), ["42."], ["devis D700220"]),
    ("three_credentials", mail("secret: S1, client_secret=FictClientSecret2026, mdp : x2y. "
                               "Merci de traiter le devis D700221."),
     ["S1", "FictClientSecret2026", "x2y"], ["devis D700221"]),
    ("repeated_key", mail("token=AAAAAAAAAAAAAAAAAAAA1 puis token=b2. Merci de traiter le devis D700222."),
     ["AAAAAAAAAAAAAAAAAAAA1", "b2."], ["devis D700222"]),
    ("url_two_params", mail("Lien https://portail.exemple.invalid/x?api_key=LongFictKey2026&sig=s1 "
                            "Merci de traiter le devis D700223."), ["LongFictKey2026", "sig=s1"], ["devis D700223"]),
    ("password_is_value", mail("Le mot de passe est Fict2026. Merci de traiter le devis D700224."), ["Fict2026"],
     ["devis D700224"]),
    ("fullwidth_key", mail("ａｐｉ＿ｋｅｙ：ｋ３ Merci de traiter le devis D700225."), ["k3", "ｋ３"], ["devis D700225"]),
    # Found while self-probing the Phase 4.2.1 screen
    ("zero_width_in_key", mail("api​_key: k4 Merci de traiter le devis D700237."), ["k4"], ["devis D700237"]),
    ("quoted_value_with_space", mail('password: "fict pass 9" Merci de traiter le devis D700238.'),
     ["fict pass 9", "pass 9"], ["devis D700238"]),
    ("nbsp_separator", mail("api_key : k5 Merci de traiter le devis D700239."), ["k5"], ["devis D700239"]),
    ("entity_in_key_name", mail("api&#95;key: k6 Merci de traiter le devis D700240."), ["k6"], ["devis D700240"]),
]


@pytest.mark.parametrize("case_id,message,secrets,keep", CREDENTIAL_CASES, ids=[c[0] for c in CREDENTIAL_CASES])
def test_explicit_credentials_redacted_without_length_threshold(case_id, message, secrets, keep):
    result = screen_authentication(message)
    assert result.route == "redact", (case_id, result.matched_rules, result.diagnostics)
    text = json.dumps(result.email, ensure_ascii=False)
    for secret in secrets:
        assert secret not in text, (case_id, secret)
    for business in keep:
        assert business in text, (case_id, business)
    assert REDACTED in text
    gated = gate_request(Catalog(), message, "simplified_schema", "chat")
    assert gated.allowed, (case_id, gated.screen.diagnostics)
    assert all(secret not in gated.user for secret in secrets), case_id


def test_canonical_text_is_what_is_sent():
    message = mail("Café &amp; garage : devis D700226 à traiter.")
    result = screen_authentication(message)
    assert result.route == "pass" and result.matched_rules == ("canonicalized_input",)
    assert result.email["body"] == "Café & garage : devis D700226 à traiter."
    gated = gate_request(Catalog(), message, "simplified_schema", "chat")
    assert "Café & garage" in gated.user and "&amp;" not in gated.user


def test_static_prompt_templates_do_not_trigger_outbound_scan():
    empty = {name: "" for name in FIELDS}
    for variant in VARIANTS:
        for transport in ("generate", "chat"):
            try:
                system, user = prompt_for(Catalog(), empty, variant, transport)
            except ValueError:
                continue
            assert scan_outbound_text(user) == [], (variant, transport)
            assert scan_outbound_text(system or "") == [], (variant, transport)


def test_outbound_scan_reads_json_escapes_as_the_model_does():
    assert scan_outbound_text('Courriel: {"body":"Code de connexion :\\n[AUTH_REDACTED]\\nMerci"}') == []
    assert scan_outbound_text('Courriel: {"body":"api_key:\\u0020k3"}')
    assert scan_outbound_text('Courriel: {"body":"pwd=\\"x\\""}')


def test_export_and_runner_share_one_gate():
    assert payload_export.gate_request is request_gate.gate_request
    assert runner_v2.gate_request is request_gate.gate_request
    assert not hasattr(payload_export, "screen_authentication")
    assert not hasattr(runner_v2, "screen_authentication")


# --- M1: false positives (Codex Medium finding 1) ---------------------------------------------
OPAQUE = "Xk7pQ2mN9vR4tL8wZ3bF6hJ1cD5gS0aE"
PRESERVED_REFERENCES = [
    ("labelled_dossier_ref", mail(f"Référence dossier : {OPAQUE}. Merci de traiter le devis D700207.")),
    ("labelled_sinistre", mail(f"Sinistre n° {OPAQUE} : merci de transmettre le rapport.")),
    ("insurer_refs", mail("Sinistre 2026.3400.123456, police POL-AX-2026-001234, contrat CT/2026/00042, "
                          "véhicule 12345-A-6, dossier 703420, devis D700227.")),
    ("plain_attachment", mail("Merci de traiter le devis D700228.", attachment="Devis_D700228_garage.pdf")),
    ("dated_attachment", mail("Rapport joint.", subject="Sinistre D700229",
                              attachment="Rapport_expertise_2026-11-30_D700229.pdf")),
]


@pytest.mark.parametrize("case_id,message", PRESERVED_REFERENCES, ids=[c[0] for c in PRESERVED_REFERENCES])
def test_legitimate_insurance_references_pass_unchanged(case_id, message):
    result = screen_authentication(message)
    assert result.route == "pass", (case_id, result.matched_rules, result.diagnostics)
    assert result.email == message and result.redaction_count == 0


@pytest.mark.parametrize("message,field", [
    (mail(f"Voici {OPAQUE} pour le devis D700230."), "body"),
    (mail("Merci de traiter le devis D700208.", attachment=f"Rapport_{OPAQUE}.pdf"), "attachment_name"),
], ids=["unlabelled_body_run", "attachment_filename_run"])
def test_unverified_opaque_content_is_held_unchanged_not_removed(message, field):
    result = screen_authentication(message)
    assert result.route == "review"
    assert "opaque_content_unverified" in result.matched_rules
    assert f"opaque_content:{field}" in result.diagnostics
    assert result.email[field] == message[field] and result.redaction_count == 0


def test_opaque_run_after_credential_label_is_redacted():
    result = screen_authentication(mail(f"Clé API : {OPAQUE}. Merci de traiter le devis D700231."))
    assert result.route == "redact" and OPAQUE not in json.dumps(result.email)


# --- M2: malformed input (Codex Medium finding 2) ---------------------------------------------
SECRET = "604817"


class ExplodingMapping(dict):
    def get(self, *args, **kwargs):
        raise RuntimeError(f"boom {SECRET}")


@pytest.mark.parametrize("value", [
    None, ["Votre code de connexion est 604817"], "Votre code de connexion est 604817", 604817,
    ExplodingMapping(body="x"),
], ids=["none", "list", "string", "int", "raising_mapping"])
def test_malformed_message_is_held_without_content(value):
    result = screen_authentication(value)
    assert result.route == "review"
    assert result.email == {name: "" for name in FIELDS}
    assert SECRET not in repr(result)


@pytest.mark.parametrize("field,value", [
    ("subject", ["Code de connexion 604817"]), ("body", {"text": "Code de connexion 604817"}),
    ("sender", b"604817@exemple.invalid"), ("quoted_history", ("> code 604817",)),
    ("attachment_name", ["code_604817.pdf"]), ("body", 604817),
], ids=["subject_list", "body_dict", "sender_bytes", "quoted_tuple", "attachment_list", "body_int"])
def test_malformed_field_is_held_with_content_free_diagnostics(field, value):
    result = screen_authentication({**mail("Merci de traiter le devis D700232."), field: value})
    assert result.route == "review" and "unsupported_field_type" in result.matched_rules
    assert result.diagnostics == (f"{field}:{type(value).__name__}",)
    assert result.email == {name: "" for name in FIELDS}
    assert SECRET not in repr(result)


def _case(n, email, **overrides):
    case = {"id": f"CHAL-P421-{n:02d}", "scenario_id": f"CHAL-P421-{n:02d}", "split": "development",
            "annotation_status": "synthetic_provisional", "email": email,
            "expected": {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS"], "priority": "P2",
                         "business_action_required": True, "requires_review": True}}
    case.update(overrides)
    return case


@pytest.mark.parametrize("raw", [
    _case(0, mail("ok"), id=[f"code {SECRET}"]),
    _case(0, mail("ok"), expected={"primary_category_id": SECRET}),
    _case(0, {**mail("ok"), f"html_{SECRET}": "x"}),
    {**_case(0, mail("ok")), f"note_{SECRET}": f"code {SECRET}"},
    _case(0, f"Votre code de connexion est {SECRET}"),
], ids=["id_list", "expected_missing_fields", "extra_email_key", "extra_case_key", "email_not_mapping"])
def test_dataset_validation_errors_are_content_free(raw):
    with pytest.raises(DatasetValidationError) as info:
        validate_cases([raw])
    rendered = "".join(traceback.format_exception(info.value))
    assert SECRET not in rendered
    assert info.value.__cause__ is None and info.value.__suppress_context__


# --- Runner, export and artifacts: the final serialized request ---------------------------------
def _fixture(emails):
    return {"provenance": "Original synthetic development challenge; provisional",
            "cases": [_case(n, email) for n, email in enumerate(emails)]}


def _mock_client(sent_raw):
    def handle(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:14b", "digest": "fake"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        assert request.url.path == "/api/chat"
        sent_raw.append(request.content)
        return httpx.Response(200, json={
            "message": {"content": json.dumps({"category_ids": ["CAT_DEVIS"], "priority": "P2",
                                               "business_action_required": True, "requires_review": False,
                                               "reason_fr": "Demande métier fictive."})},
            "done": True, "done_reason": "stop", "prompt_eval_count": 300, "eval_count": 30,
            "total_duration": 100000000, "load_duration": 0})
    client = OllamaClient("http://127.0.0.1:11435", 5, 0)
    client.http.close()
    client.http = httpx.Client(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(handle))
    return client


def _views(raw_bodies):
    """Every way a secret could appear in a serialized request: raw bytes and decoded JSON."""
    views = []
    for body in raw_bodies:
        views.append(body.decode("utf-8"))
        payload = json.loads(body)
        views.append(json.dumps(payload, ensure_ascii=False))
        views.extend(m["content"] for m in payload.get("messages", []))
    return "\n".join(views)


MALFORMED_EMAILS = [
    {**mail(), "subject": [f"Code {SECRET}"]},
    {**mail(), "body": [f"code {SECRET}"]},
    {**mail(), "sender": {"addr": f"{SECRET}@exemple.invalid"}},
    {**mail("Merci de traiter le devis D700233."), "attachment_name": [f"code_{SECRET}.pdf"]},
]


def test_runner_final_requests_exports_and_artifacts_hold_no_secret(tmp_path, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    credential_emails = [c[1] for c in CREDENTIAL_CASES]
    held_emails = [mail(f"Voici {OPAQUE} pour le devis D700230."), *MALFORMED_EMAILS]
    preserved = [c[1] for c in PRESERVED_REFERENCES]
    emails = credential_emails + held_emails + preserved
    secrets = sorted({s for c in CREDENTIAL_CASES for s in c[2]} | {SECRET})
    dataset = tmp_path / "phase421.json"
    dataset.write_text(json.dumps(_fixture(emails), ensure_ascii=False), encoding="utf-8")
    sent_raw = []
    client = _mock_client(sent_raw)
    settings = replace(Settings(), models=("qwen2.5:14b",), dataset=dataset, keep_alive="10s", retries=0)
    try:
        run = run_variant("development", settings, "simplified_schema", transport="chat",
                          dataset_kind="challenge", client=client,
                          registry=SyntheticRegistry.for_test_fixture(dataset, "challenge"), candidate_phase31=True,
                          checkpoint=tmp_path / "progress.json")
    finally:
        client.http.close()
    export_payloads(run, dataset, tmp_path / "payloads")
    out, err = capsys.readouterr()

    items = {x["case_id"]: x for x in run["models"][0]["predictions"]}
    for n in range(len(credential_emails)):
        assert items[f"CHAL-P421-{n:02d}"]["status"] == "valid"
    for n in range(len(credential_emails), len(credential_emails) + len(held_emails)):
        item = items[f"CHAL-P421-{n:02d}"]
        assert item["status"] == "security_review" and "prompt_hash" not in item
    assert len(sent_raw) == 1 + len(credential_emails) + len(preserved)

    requests = _views(sent_raw[1:])
    for message in preserved:
        assert json.dumps(message["body"], ensure_ascii=False)[1:-1] in requests
    for _, _, _, keep in CREDENTIAL_CASES:
        assert all(text in requests for text in keep)
    artifacts = {
        "serialized model requests": requests,
        "run result": json.dumps(run, ensure_ascii=False),
        "checkpoint": (tmp_path / "progress.json").read_text(encoding="utf-8"),
        "prompts.jsonl": (tmp_path / "payloads" / "prompts.jsonl").read_text(encoding="utf-8"),
        "schema.json": (tmp_path / "payloads" / "schema.json").read_text(encoding="utf-8"),
        "console": out + err,
        "logs": caplog.text,
    }
    for name, text in artifacts.items():
        for secret in secrets:
            assert secret not in text, (name, secret)
    records = [json.loads(line) for line in artifacts["prompts.jsonl"].splitlines()]
    assert [x["request_payload"] for x in records if not x["inference_bypassed"]] == [
        json.loads(body) for body in sent_raw]


def test_export_withholds_legacy_records_the_gate_would_not_send(tmp_path):
    """Legacy (non-candidate) runs sent raw text; their export must still pass the gate."""
    emails = [mail("api_key: k3Y9x. Merci de traiter le devis D700234."),
              mail("Merci de traiter le devis D700235.")]
    dataset = tmp_path / "legacy.json"
    dataset.write_text(json.dumps(_fixture(emails), ensure_ascii=False), encoding="utf-8")
    sent_raw = []
    client = _mock_client(sent_raw)
    settings = replace(Settings(), models=("qwen2.5:14b",), dataset=dataset, keep_alive="10s", retries=0)
    try:
        run = run_variant("development", settings, "simplified_schema", transport="chat",
                          dataset_kind="challenge", client=client,
                          registry=SyntheticRegistry.for_test_fixture(dataset, "challenge"))
    finally:
        client.http.close()
    # Documented legacy behaviour (unchanged for reproducibility): no candidate gate at run time.
    assert "k3Y9x" in _views(sent_raw)
    export_payloads(run, dataset, tmp_path / "payloads")
    text = (tmp_path / "payloads" / "prompts.jsonl").read_text(encoding="utf-8")
    assert "k3Y9x" not in text
    records = {r.get("case_id"): r for r in map(json.loads, text.splitlines())}
    withheld = records["CHAL-P421-00"]
    assert withheld["reason"] == "withheld_by_security_gate" and withheld["gate_route"] == "redact"
    assert records["CHAL-P421-01"]["inference_bypassed"] is False


def test_legacy_runner_holds_malformed_input_without_sending_it(tmp_path):
    dataset = tmp_path / "legacy_malformed.json"
    dataset.write_text(json.dumps(_fixture([MALFORMED_EMAILS[1], mail("Merci de traiter le devis D700236.")]),
                                  ensure_ascii=False), encoding="utf-8")
    sent_raw = []
    client = _mock_client(sent_raw)
    settings = replace(Settings(), models=("qwen2.5:14b",), dataset=dataset, keep_alive="10s", retries=0)
    try:
        run = run_variant("development", settings, "simplified_schema", transport="chat",
                          dataset_kind="challenge", client=client,
                          registry=SyntheticRegistry.for_test_fixture(dataset, "challenge"), checkpoint=tmp_path / "p.json")
    finally:
        client.http.close()
    items = run["models"][0]["predictions"]
    assert items[0]["status"] == "input_validation_hold" and items[0]["input_diagnostics"] == ["body:list"]
    assert items[1]["status"] == "valid"
    assert len(sent_raw) == 2  # warm-up + the valid message only
    surfaces = _views(sent_raw) + json.dumps(run) + (tmp_path / "p.json").read_text(encoding="utf-8")
    assert SECRET not in surfaces


def test_challenge_loader_rejects_bad_metadata_without_content(tmp_path):
    bad = _fixture([mail("ok")])
    bad["cases"][0]["expected"]["requires_review"] = f"code {SECRET}"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(DatasetValidationError) as info:
        _challenge(path, Catalog())
    assert SECRET not in "".join(traceback.format_exception(info.value))
    stream = io.StringIO()
    traceback.print_exception(info.value, file=stream)
    assert "expected.requires_review" in stream.getvalue()
