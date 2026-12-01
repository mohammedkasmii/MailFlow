"""Synthetic OTP screen before model inference."""
from __future__ import annotations

import re


def screen_security_notification(email: dict[str, str]) -> dict | None:
    current = f"{email.get('subject', '')}\n{email.get('body', '')}"
    # Require a current authentication-code purpose and a clearly synthetic
    # placeholder. Quoted codes alone never trigger a bypass.
    purpose = re.search(r"\b(code (?:de connexion|temporaire|d'authentification|de vérification)|otp|authentification)\b", current, re.I)
    placeholder = re.search(r"\[(?:CODE_FICTIF|OTP_EXEMPLE|CODE_TEST)\]", email.get("body", ""), re.I)
    business_request = re.search(r"\b(devis|sinistre|facture|rapport|expertise|garage|quittance)\b", email.get("body", ""), re.I)
    if not purpose or not placeholder or business_request:
        return None
    return {"primary_category_id": "CAT_AUTO_SYSTEME", "category_ids": ["CAT_AUTO_SYSTEME"],
            "priority": "P4", "business_action_required": False, "requires_review": False,
            "reason_fr": "Notification de sécurité synthétique reconnue sans inférence.",
            "intent_ids": None, "flags": None, "evidence": None, "extracted_references": None,
            "field_availability": {"intent_ids": "unavailable", "flags": "unavailable", "evidence": "unavailable", "extracted_references": "unavailable"}}
