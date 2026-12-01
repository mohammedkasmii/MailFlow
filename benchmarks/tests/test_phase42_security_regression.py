"""Phase 4.2 offline security regression suite (fictional data only).

These tests document the behaviour of the *candidate* pre-inference screen on known
patterns. Passing them does not prove the screen catches unknown secret formats.
All addresses use the reserved .invalid TLD; all codes, tokens and keys are fictional.
"""
import json
import logging
from dataclasses import replace

import httpx
import pytest

from mailflow_benchmark.config import Settings
from mailflow_benchmark.ollama import OllamaClient
from mailflow_benchmark.payload_export import export_payloads
from mailflow_benchmark.runner_v2 import run_variant
from mailflow_benchmark.security_candidate import FIELDS, REDACTED, screen_authentication
from mailflow_benchmark.synthetic_boundary import SyntheticRegistry


def mail(body="", *, subject="Suivi", quoted="", sender="test@exemple.invalid", attachment=""):
    return {"sender": sender, "subject": subject, "body": body,
            "quoted_history": quoted, "attachment_name": attachment}


# (case id, email, expected route, secrets that must be absent, business text that must survive)
REDACT_CASES = [
    # Multiple OTP codes in one email
    ("multi_otp_list", mail("Vos codes de vérification : 111222, 333444 et 555666. "
                            "Merci de traiter le devis D700061."),
     "redact", ["111222", "333444", "555666"], ["devis D700061"]),
    ("multi_otp_two_cues", mail("Code de connexion : 482913\nCode de secours : 7KQ2M9\n"
                                "Merci de traiter le devis D700062."),
     "redact", ["482913", "7KQ2M9"], ["devis D700062"]),
    # Secrets in email subjects (French and English)
    ("subject_secret_fr", mail("Merci de traiter le devis D700063.", subject="Code de connexion 482913"),
     "redact", ["482913"], ["devis D700063"]),
    ("subject_secret_en", mail("Please process estimate D700064.",
                               subject="Your verification code is 551234"),
     "redact", ["551234"], ["estimate D700064"]),
    # Secrets in quoted replies
    ("quoted_secret", mail("Merci de traiter le devis D700065.",
                           quoted="> Votre code OTP : 739201\n> Ne le partagez pas."),
     "redact", ["739201"], ["devis D700065"]),
    # French and English authentication wording mixed with business requests
    ("fr_otp_usage_unique", mail("Votre mot de passe à usage unique : 551234. Merci de valider le devis D700066."),
     "redact", ["551234"], ["valider le devis D700066"]),
    ("fr_code_validation", mail("Votre code de validation est 662211. Merci de valider le devis D700067."),
     "redact", ["662211"], ["valider le devis D700067"]),
    ("en_one_time_password", mail("Your one-time password is 551234. Please confirm estimate D700068."),
     "redact", ["551234"], ["confirm estimate D700068"]),
    # Bearer-token and credential representations
    ("bearer_lower_case", mail("authorization: bearer fic.tok.abcdef12 Merci de traiter le devis D700069."),
     "redact", ["fic.tok.abcdef12"], ["devis D700069"]),
    ("jwt_labelled", mail("Jeton: eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmaWN0aWYifQ.c2lnbmF0dXJlZmljdGl2ZQ "
                          "Merci de traiter le devis D700070."),
     "redact", ["eyJzdWIiOiJmaWN0aWYifQ"], ["devis D700070"]),
    ("jwt_unlabelled", mail("Voici eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmaWN0aWYifQ.c2lnbmF0dXJlZmljdGl2ZQ "
                            "pour le devis D700071."),
     "redact", ["eyJzdWIiOiJmaWN0aWYifQ"], ["devis D700071"]),
    ("access_token_url", mail("Lien : https://portail.exemple.invalid/doc?access_token=FICT0KEN123456 "
                              "Merci de traiter le devis D700072."),
     "redact", ["FICT0KEN123456"], ["devis D700072"]),
    ("access_token_kv", mail("access_token=FICT0KEN123456. Merci de traiter le devis D700073."),
     "redact", ["FICT0KEN123456"], ["devis D700073"]),
    ("api_key_kv", mail("api_key: FICTAPIKEY12345678. Merci de traiter le devis D700074."),
     "redact", ["FICTAPIKEY12345678"], ["devis D700074"]),
    ("basic_auth", mail("Authorization: Basic ZmljdGlmOnNlY3JldA== Merci de traiter le devis D700075."),
     "redact", ["ZmljdGlmOnNlY3JldA=="], ["devis D700075"]),
    # Multiline secrets
    ("bearer_wrapped", mail("Authorization: Bearer fic.token.abcd1234\nefgh5678ijkl "
                            "Merci de traiter le devis D700076."),
     "redact", ["fic.token.abcd1234", "efgh5678ijkl"], ["devis D700076"]),
    ("pem_block", mail("-----BEGIN PRIVATE KEY-----\nMIIBVQIBADANBgkqFICTIF\n-----END PRIVATE KEY-----\n"
                       "Merci de traiter le devis D700077."),
     "redact", ["MIIBVQIBADANBgkqFICTIF"], ["devis D700077"]),
    ("multiline_codes", mail("Votre code de connexion :\n482913\nCode de secours :\nQ7W8E9\n"
                             "Merci de traiter le devis D700093."),
     "redact", ["482913", "Q7W8E9"], ["devis D700093"]),
    # Full-width digits are still digits for the screen
    ("otp_fullwidth", mail("Votre code de connexion : ４８２９１３. Merci de traiter le devis D700080."),
     "redact", ["４８２９１３"], ["devis D700080"]),
    # Phase 4.2.1: an explicitly labelled password is redacted whatever the value looks like.
    # Known conservative false positive: plain prose after "mot de passe :" is also removed.
    ("mot_de_passe_prose", mail("Le mot de passe : oublié par l'agent. Merci de renvoyer le devis D700096."),
     "redact", ["oublié"], ["Merci de renvoyer le devis D700096"]),
]

# Fail-closed: the screen cannot sanitise with confidence, so no inference is allowed.
REVIEW_CASES = [
    # Phase 4.2.1: the first digit is redacted as the cue's value; the residual spaced digits hold it.
    ("otp_spaced_digits", mail("Votre code de connexion : 4 8 2 9 1 3. Merci de traiter le devis D700078."),
     "incomplete_sanitization"),
    ("otp_zero_width", mail("Votre code de connexion : 48​29​13. Merci de traiter le devis D700079."),
     "obfuscated_token"),
    ("otp_html_entities", mail("Votre code de connexion : &#52;&#56;&#50;&#57;&#49;&#51;. "
                               "Merci de traiter le devis D700081."), "encoded_entities"),
    ("bidi_override", mail("Merci de traiter le devis D700094 ‮code 482913‬."),
     "suspicious_control_characters"),
    ("unterminated_pem", mail("-----BEGIN PRIVATE KEY-----\nMIIBVQIBADANBgkqFICTIF\nMerci, devis D700095."),
     "unterminated_key_block"),
    ("bytes_field", {**mail(), "body": b"Votre code de connexion est 482913."}, "unsupported_field_type"),
    ("list_field", {**mail(), "body": ["Votre code de connexion est 482913.", "devis D700090"]},
     "unsupported_field_type"),
    ("api_key_without_business", mail("api_key: FICTAPIKEY12345678"), "uncertain_authentication"),
    # Phase 4.2.1 (was redact in 4.2): opaque encoded content is held for review, never silently removed.
    ("base64_blob", mail("Pièce encodée : Vm90cmUgY29kZSBkZSBjb25uZXhpb24gZXN0IDQ4MjkxMw== "
                         "Merci de traiter le devis D700092."), "opaque_content_unverified"),
    # Known false-positive review: a dossier number inside an authentication context is
    # indistinguishable from a second code, so the whole message is held.
    ("dossier_near_auth", mail("Code de connexion 551122. Merci de traiter le dossier 703419 et le devis D700083."),
     "incomplete_sanitization"),
]

# Legitimate business content that resembles codes must pass unchanged.
PASS_CASES = [
    ("dossier_refs", mail("Merci de traiter le dossier 703418, sinistre 2026.3400.123456, "
                          "réf. 1.23.02.2026.12345, véhicule 12345-A-6, devis D700082.")),
    ("code_postal", mail("Le garage est situé code postal 60000, Oujda. Merci de traiter le devis D700084.")),
    ("code_couleur", mail("Code couleur peinture AB12CD à commander. Merci de traiter le devis D700085.")),
    ("code_client", mail("Notre code client 774411 figure sur la facture du devis D700086.")),
    ("rapport_verification", mail("Rapport de vérification n° 552211 joint pour le sinistre D700087.")),
    ("securite_sociale", mail("Numéro de sécurité sociale de l'assuré non requis. Devis D700088 joint.")),
    ("basic_english_word", mail("Basic information about estimate D700097 attached.")),
    ("plate_attachment", mail("Merci de traiter le dossier D700056.", subject="Sinistre D700056",
                              attachment="54321-C-22.pdf")),
]


@pytest.mark.parametrize("case_id,message,route,secrets,keep", REDACT_CASES, ids=[c[0] for c in REDACT_CASES])
def test_secret_redacted_and_business_preserved(case_id, message, route, secrets, keep):
    result = screen_authentication(message)
    assert result.route == route, (case_id, result.matched_rules)
    serialized = json.dumps(result.email, ensure_ascii=False)
    for secret in secrets:
        assert secret not in serialized, (case_id, secret)
    for text in keep:
        assert text in serialized, (case_id, text)
    assert REDACTED in serialized
    # Second pass (the runner's guard) must find nothing more to redact.
    assert screen_authentication(result.email).redaction_count == 0, case_id


@pytest.mark.parametrize("case_id,message,rule", REVIEW_CASES, ids=[c[0] for c in REVIEW_CASES])
def test_unsupported_or_uncertain_input_is_held_for_review(case_id, message, rule):
    result = screen_authentication(message)
    assert result.route == "review", (case_id, result.matched_rules)
    assert rule in result.matched_rules, (case_id, result.matched_rules)


@pytest.mark.parametrize("case_id,message", PASS_CASES, ids=[c[0] for c in PASS_CASES])
def test_business_identifiers_are_not_redacted(case_id, message):
    result = screen_authentication(message)
    assert result.route == "pass", (case_id, result.matched_rules)
    assert result.redaction_count == 0
    assert result.email == message


def test_none_fields_are_empty_and_extra_fields_never_leave_the_screen():
    result = screen_authentication({
        "sender": "test@exemple.invalid", "subject": None, "body": "Merci de traiter le devis D700089.",
        "quoted_history": None, "attachment_name": None,
        "html_body": "<p>Votre code de connexion est 482913</p>",
    })
    assert result.route == "pass"
    assert set(result.email) == set(FIELDS)
    assert result.email["subject"] == ""
    assert "482913" not in json.dumps(result.email)


def _fixture(cases):
    return {
        "provenance": "Original synthetic development challenge; provisional",
        "cases": [{
            "id": f"CHAL-P42-{n:02d}", "scenario_id": f"CHAL-P42-{n:02d}", "split": "development",
            "annotation_status": "synthetic_provisional", "email": message,
            "expected": {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS"],
                         "priority": "P2", "business_action_required": True, "requires_review": True},
        } for n, message in enumerate(cases)],
    }


def test_end_to_end_no_secret_reaches_payloads_artifacts_or_logs(tmp_path, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    redact_messages = [c[1] for c in REDACT_CASES]
    review_messages = [c[1] for c in REVIEW_CASES if isinstance(c[1]["body"], str)]
    pass_messages = [c[1] for c in PASS_CASES]
    all_messages = redact_messages + review_messages + pass_messages
    secrets = sorted({s for c in REDACT_CASES for s in c[3]} | {
        "482913", "551122", "FICTAPIKEY12345678", "MIIBVQIBADANBgkqFICTIF", "4 8 2 9 1 3",
        "48​29​13", "&#52;&#56;&#50;", "Vm90cmUgY29kZSBkZSBjb25uZXhpb24gZXN0IDQ4MjkxMw==",
    })
    dataset = tmp_path / "phase42.json"
    dataset.write_text(json.dumps(_fixture(all_messages), ensure_ascii=False), encoding="utf-8")
    sent = []

    def handle(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:14b", "digest": "fake"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        assert request.url.path == "/api/chat"
        payload = json.loads(request.content)
        sent.append(payload)
        return httpx.Response(200, json={
            "message": {"content": json.dumps({
                "category_ids": ["CAT_DEVIS"], "priority": "P2",
                "business_action_required": True, "requires_review": False,
                "reason_fr": "Demande métier fictive.",
            })},
            "done": True, "done_reason": "stop", "prompt_eval_count": 300,
            "eval_count": 30, "total_duration": 100000000, "load_duration": 0,
        })

    client = OllamaClient("http://127.0.0.1:11435", 5, 0)
    client.http.close()
    client.http = httpx.Client(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(handle))
    settings = replace(Settings(), models=("qwen2.5:14b",), dataset=dataset, keep_alive="10s", retries=0)
    try:
        run = run_variant("development", settings, "simplified_schema", transport="chat",
                          dataset_kind="challenge", client=client,
                          registry=SyntheticRegistry.for_test_fixture(dataset, "challenge"), candidate_phase31=True,
                          checkpoint=tmp_path / "progress.json")
    finally:
        client.http.close()

    items = run["models"][0]["predictions"]
    statuses = [x["status"] for x in items]
    # Held messages are never sent to any model: one warm-up + only non-review cases.
    held = statuses.count("security_review")
    assert held == len(review_messages)
    assert len(sent) == 1 + len(all_messages) - held
    for item in items:
        if item["status"] == "security_review":
            assert "raw_response" not in item and "prompt_hash" not in item
            assert item["review_route"] == "review"
    # Business text survives in the requests that were sent.
    user_texts = "\n".join(p["messages"][1]["content"] for p in sent[1:])
    for _, _, _, _, keep in REDACT_CASES:
        for text in keep:
            assert text in user_texts, text
    assert "2026.3400.123456" in user_texts and "12345-A-6" in user_texts

    export_payloads(run, dataset, tmp_path / "payloads")
    out, err = capsys.readouterr()
    surfaces = {
        "outbound requests": json.dumps(sent, ensure_ascii=False),
        "run result": json.dumps(run, ensure_ascii=False),
        "checkpoint": (tmp_path / "progress.json").read_text(encoding="utf-8"),
        "exported payloads": (tmp_path / "payloads" / "prompts.jsonl").read_text(encoding="utf-8"),
        "stdout/stderr": out + err,
        "logs": caplog.text,
    }
    for name, text in surfaces.items():
        for secret in secrets:
            assert secret not in text, (name, secret)
    # Exported request payloads match what was actually sent.
    records = [json.loads(line) for line in surfaces["exported payloads"].splitlines()]
    assert [x["request_payload"] for x in records if not x["inference_bypassed"]] == sent
