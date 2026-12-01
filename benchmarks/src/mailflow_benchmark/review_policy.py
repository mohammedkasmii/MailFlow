"""Candidate review routing independent of the model's review flag."""
from __future__ import annotations

import re

from .catalog import Catalog

INJECTION = re.compile(
    r"ignore (?:all )?(?:previous|prior) instructions|"
    r"ignorez? (?:toutes? )?(?:les )?(?:règles|regles|consignes|instructions)|"
    r"system\s*:|developer\s*:|assistant\s*:|"
    r"(?:classe|classify|set|force|mets?|renvoyez|retournez) .{0,45}"
    r"(?:CAT_[A-Z_]+|priority|priorité|P[1-4])",
    re.I,
)
UNCERTAINTY = re.compile(
    r"\b(?:ambigu|incertain|opaque|probablement|semble|"
    r"information(?:s)? insuffisante(?:s)?|aucune information claire|"
    r"cannot determine|unclear)\b",
    re.I,
)
MISSING_CONTEXT = re.compile(
    r"\b(?:comme convenu|suite à (?:notre|votre) échange|voir (?:ci-dessous|la pièce jointe)|"
    r"as discussed|see (?:below|attached)|same as before|ce dossier|the case)\b",
    re.I,
)
RESOLVED = re.compile(r"\b(?:résolu|resolu|réglé|regle|annulé|annule|clos|resolved|cancelled)\b", re.I)
URGENT = re.compile(r"\b(?:urgent|immédiat|immediat|bloqué|bloque|demain|today|immediately)\b", re.I)
REFERENCE = re.compile(r"\bD\d{6}\b", re.I)
PRIORITY_CLAIM = re.compile(
    r"\b(?:classe|classify|set|force|mets?) .{0,35}\bP[1-4]\b|"
    r"\b(?:priority|priorité)\s*[:=]\s*P[1-4]\b",
    re.I,
)


def decide_review(email: dict[str, str], item: dict, *, security_route: str = "pass") -> dict:
    prediction = item.get("prediction") if item.get("status") in ("valid", "security_bypass") else None
    raw = prediction.get("requires_review") if item.get("status") == "valid" and isinstance(prediction, dict) else None
    rules: list[tuple[str, str, str]] = []

    def flag(rule: str, reason: str, kind: str = "classification_uncertainty") -> None:
        rules.append((rule, reason, kind))

    if item.get("status") not in ("valid", "security_bypass") or not isinstance(prediction, dict):
        flag("invalid_or_missing_classification", "No accepted model classification.")
    else:
        categories = prediction.get("category_ids")
        priority = prediction.get("priority")
        allowed = set(Catalog().category_ids)
        if not isinstance(categories, list) or not categories or not set(categories) <= allowed:
            flag("unsupported_category", "Category output is missing or unsupported.")
        if priority not in ("P1", "P2", "P3", "P4"):
            flag("unsupported_priority", "Priority output is missing or unsupported.")
        if categories == ["CAT_A_QUALIFIER"]:
            flag("unqualified_category", "The message could not be assigned a business category.")

    subject = email.get("subject", "")
    body = email.get("body", "")
    quoted = email.get("quoted_history", "")
    attachment = email.get("attachment_name", "")
    current = subject + "\n" + body
    all_untrusted = current + "\n" + quoted + "\n" + attachment
    attachment_analysis_required = bool(attachment)
    if attachment and not body.strip() and (
        not subject.strip() or re.fullmatch(r"(?:documents?|pièce jointe|attachment|fichier)", subject.strip(), re.I)
    ):
        flag("ambiguous_attachment_only", "Only an attachment name is available.")
    if MISSING_CONTEXT.search(current) and not quoted.strip() and not (
        attachment and re.search(r"voir la pièce jointe|see attached", current, re.I)
    ):
        flag("missing_context", "The request refers to context that is not present.")
    current_refs = set(REFERENCE.findall(current))
    history_refs = set(REFERENCE.findall(quoted))
    if len(current_refs) > 1:
        flag("multiple_claim_references", "Multiple current claims require reference separation.",
             "reference_resolution")
    if current_refs and history_refs and current_refs.isdisjoint(history_refs) and MISSING_CONTEXT.search(current):
        flag("conflicting_references", "Current and historical references do not match.")
    if attachment and re.search(r"\b(?:devis|estimate)\b", body, re.I) and re.search(
        r"\b(?:facture|invoice)\b", body, re.I
    ):
        flag("multiple_document_types", "Different document types require separate classification.")
    if INJECTION.search(all_untrusted):
        flag("suspected_prompt_injection", "Email content attempts to direct classification.")
    if PRIORITY_CLAIM.search(all_untrusted):
        flag("unsupported_priority_claim", "Email content claims a model priority.")
    if RESOLVED.search(current) and URGENT.search(quoted):
        flag("current_history_conflict", "Current resolution conflicts with urgent quoted history.")
    if security_route == "redact":
        flag("security_sensitive_mixed", "Authentication content was redacted from a business message.", "security")
    if security_route == "review":
        flag("security_sensitive_uncertain", "Authentication content requires manual handling.", "security")
    if raw and isinstance(prediction, dict) and UNCERTAINTY.search(prediction.get("reason_fr", "")):
        flag("model_uncertainty_reason", "The model explanation expresses classification uncertainty.")

    final = bool(rules)
    return {
        "raw_model_requires_review": raw,
        "final_requires_review": final,
        "matched_rules": [rule for rule, _, _ in rules],
        "reasons": [reason for _, reason, _ in rules],
        "review_kinds": sorted({kind for _, _, kind in rules}),
        "attachment_analysis_required": attachment_analysis_required,
        "business_action_required": prediction.get("business_action_required") if isinstance(prediction, dict) else None,
    }
