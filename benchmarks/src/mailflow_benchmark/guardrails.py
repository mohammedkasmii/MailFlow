"""Conservative candidate business guardrails, active only in hybrid runs."""
from __future__ import annotations

import re
from .variants import rule_config


def _has(text: str, pattern: str) -> bool:
    return re.search(pattern, text, re.IGNORECASE) is not None


def evaluate_priority(email: dict[str, str], original_priority: str | None) -> dict:
    current = f"{email.get('subject', '')}\n{email.get('body', '')}"
    body = email.get("body", "")
    rules = []
    evidence = []
    resolved = _has(body, r"\b(résolu|resolu|accord confirmé|accord confirme|livraison principale réussie|aucune action|sans nouvelle demande|annulée|annulee)\b")
    immediate = _has(body, r"\b(aujourd'hui|ce jour|immédiat|immediat|sans délai|sans delai|avant ce soir|demain)\b")
    blocked = _has(body, r"\b(bloqu[ée]|immobilis[ée]|empêche|empeche|bloque l'indemnisation|rapport manquant bloque)\b")
    consequence = _has(body, r"\b(véhicule|vehicule|garage|indemnisation|rapport|sinistre)\b")
    repeated = _has(body, r"\b(relances? répétées?|relances? repetees?|plusieurs rappels|troisième relance|troisieme relance|quatrième rappel|quatrieme rappel|toujours sans réponse|toujours sans reponse)\b")
    if not resolved and blocked and consequence and immediate:
        rules.append("GUARD_BLOCKAGE_IMMEDIATE")
        evidence.append("current body: blockage, consequence and immediate response")
    if not resolved and repeated and blocked and consequence:
        rules.append("GUARD_REPEAT_CONSEQUENCE")
        evidence.append("current body: unresolved repeated follow-up with consequence")
    if not resolved and _has(body, r"\b(tribunal|greffe|réquisition|requisition|audience)\b") and immediate:
        rules.append("GUARD_JUDICIAL_ACTIVE")
        evidence.append("current body: active judicial request and near deadline")
    if not resolved and _has(body, r"\b(direction|directeur|réclamation formelle|reclamation formelle|réclamation officielle|reclamation officielle)\b") and _has(body, r"\b(explications|répondre|repondre|réponse|reponse|saisie)\b") and immediate:
        rules.append("GUARD_MANAGEMENT_ESCALATION")
        evidence.append("current body: formal escalation and immediate demand")
    if not resolved and _has(current, r"\b(SMTP|delivery failed|550 [245]\.)\b") and _has(body, r"\b(seul destinataire|n'a pas été livré|n'a pas ete livre|rapport judiciaire|critique)\b"):
        rules.append("GUARD_CRITICAL_DELIVERY")
        evidence.append("current message: critical delivery failure")
    enabled = set(rule_config()["priority_rule_ids"])
    rules = [x for x in rules if x in enabled]
    final = "P1" if rules else original_priority
    return {"original_priority": original_priority, "final_priority": final,
            "matched_rule_ids": rules, "evidence": evidence if rules else [],
            "route": "urgent_review" if original_priority is None and rules else ("review" if original_priority is None else "automatic")}
