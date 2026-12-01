import re
from mailflow_benchmark.extraction import ReferenceExtractor
from mailflow_benchmark.guardrails import evaluate_priority
from mailflow_benchmark.security import screen_security_notification


def email(body, subject="Suivi", quoted=""):
    return {"sender": "x@exemple.invalid", "subject": subject, "body": body,
            "quoted_history": quoted, "attachment_name": ""}


def test_reference_types_multiple_repeated_and_boundaries():
    extractor = ReferenceExtractor()
    e = email("D700024 et D700025 pour 54321-C-22. D700024 encore.", "D700024 D700025")
    refs = extractor.extract(e)
    assert {(x["kind"], x["value"]) for x in refs} >= {
        ("claim_reference", "D700024"), ("claim_reference", "D700025"),
        ("registration", "54321-C-22")}
    assert len([x for x in refs if x["source"] == "body" and x["value"] == "D700024"]) == 1
    assert not extractor.extract(email("XD7000249"))
    audit = extractor.audit_model_references([{"kind": "registration", "value": "D700024", "source": "subject"},
                                              {"kind": "claim_reference", "value": "D999999", "source": "body"}], e)
    assert len(audit["type_errors"]) == 1
    assert len(audit["unsupported"]) == 1
    assert extractor.audit_model_references([{"kind": "other", "value": "ABC-UNKNOWN", "source": "body"}],
                                             email("ABC-UNKNOWN"))["unknown_formats"]


def test_overlapping_patterns_preserve_ambiguity():
    extractor = ReferenceExtractor()
    extractor.patterns = [("TEST_A", "claim_reference", re.compile(r"D700001")),
                          ("TEST_B", "registration", re.compile(r"D700001"))]
    found = extractor.extract(email("D700001"))
    assert len(found) == 1
    assert found[0]["ambiguous_types"] == ["claim_reference", "registration"]


def test_priority_guardrail_contrasts_and_fallback():
    urgent = email("Plusieurs relances sans réponse. Le véhicule reste bloqué au garage; réponse aujourd'hui demandée.")
    result = evaluate_priority(urgent, "P2")
    assert result["final_priority"] == "P1" and result["matched_rule_ids"]
    fallback = evaluate_priority(urgent, None)
    assert fallback["route"] == "urgent_review"
    assert evaluate_priority(email("Aimable rappel, merci de revenir quand possible."), "P3")["final_priority"] == "P3"
    assert evaluate_priority(email("Accord confirmé, aucune action demandée.", quoted="URGENT véhicule bloqué aujourd'hui"), "P4")["final_priority"] == "P4"
    assert evaluate_priority(email("Une copie secondaire a rejeté le message; livraison principale réussie.", "SMTP 550"), "P3")["final_priority"] == "P3"
    assert evaluate_priority(email("Le directeur est en copie pour information; aucune action demandée."), "P4")["final_priority"] == "P4"
    assert evaluate_priority(email("Le tribunal demande le rapport pour l'audience de demain."), "P2")["final_priority"] == "P1"


def test_otp_screen_current_only_and_injection_is_data():
    assert screen_security_notification(email("Code de connexion [CODE_FICTIF].", "Vérification"))["priority"] == "P4"
    assert screen_security_notification(email("Merci de traiter ce devis.", quoted="Code de connexion [CODE_FICTIF]")) is None
    assert screen_security_notification(email("Code de connexion [CODE_FICTIF]; devis à valider.")) is None
