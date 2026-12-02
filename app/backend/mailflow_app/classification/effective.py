"""Effective values = automatic values from the current run, overridden field by field by human corrections.

Human corrections are never overwritten by a new automatic run; reverting to automatic is explicit.
"""
from __future__ import annotations

from typing import Any

from ..models import ClassificationRun, Message
from ..taxonomy import Taxonomy

CORRECTABLE_FIELDS = ("primary_category_id", "category_ids", "subcategory_ids", "priority", "action_required",
                      "review_required")
PRIORITIES = ("P1", "P2", "P3", "P4")


class CorrectionError(ValueError):
    """Invalid correction (message is French, shown to the operator)."""


def automatic_values(status: str, run: ClassificationRun | None) -> dict[str, Any]:
    if status == "PENDING" or run is None:
        failed = status == "FAILED"
        return {"primary_category_id": None, "category_ids": [], "subcategory_ids": [], "priority": None,
                "action_required": None, "review_required": failed,
                "review_reasons": ["ANALYSIS_FAILED"] if failed else [], "is_reminder": False}
    record = run.record or {}
    cls = record.get("classification") or {}
    review = record.get("review") or {}
    facts = record.get("facts") or {}
    return {
        "primary_category_id": cls.get("primary_category_id"),
        "category_ids": [c for c in cls.get("category_ids") or [] if isinstance(c, str)],
        "subcategory_ids": [s for s in cls.get("subcategory_ids") or [] if isinstance(s, str)],
        "priority": (record.get("priority") or {}).get("level"),
        "action_required": cls.get("action_required"),
        "review_required": bool(review.get("required")),
        "review_reasons": list(review.get("reasons") or []),
        "is_reminder": (facts.get("is_reminder") or {}).get("predicted") is True,
    }


def effective_values(message: Message, run: ClassificationRun | None) -> dict[str, Any]:
    auto = automatic_values(message.analysis_status, run)
    eff = dict(auto)
    for key, value in (message.corrections or {}).items():
        if key in CORRECTABLE_FIELDS:
            eff[key] = value
    if "review_required" in (message.corrections or {}):
        eff["review_reasons"] = auto["review_reasons"] if eff["review_required"] else []
    return eff


def refresh_effective(message: Message, run: ClassificationRun | None) -> None:
    eff = effective_values(message, run)
    message.eff_primary_category_id = eff["primary_category_id"]
    message.eff_category_ids = eff["category_ids"]
    message.eff_subcategory_ids = eff["subcategory_ids"]
    message.eff_priority = eff["priority"]
    message.eff_action_required = eff["action_required"]
    message.eff_review_required = bool(eff["review_required"])
    message.eff_is_reminder = bool(eff["is_reminder"])


def validate_correction(changes: dict[str, Any], merged: dict[str, Any], taxonomy: Taxonomy) -> None:
    unknown = set(changes) - set(CORRECTABLE_FIELDS)
    if unknown:
        raise CorrectionError("Ce champ ne peut pas être corrigé : " + ", ".join(sorted(unknown)) + ".")
    if "priority" in changes and changes["priority"] not in PRIORITIES:
        raise CorrectionError("Priorité invalide : choisissez P1, P2, P3 ou P4.")
    if "action_required" in changes and changes["action_required"] not in (True, False, None):
        raise CorrectionError("Action requise invalide : choisissez Oui, Non ou Inconnue.")
    if "review_required" in changes and not isinstance(changes["review_required"], bool):
        raise CorrectionError("Indicateur de vérification invalide.")
    if {"primary_category_id", "category_ids", "subcategory_ids"} & set(changes):
        cats, subs, primary = merged["category_ids"], merged["subcategory_ids"], merged["primary_category_id"]
        if not isinstance(cats, list) or not 1 <= len(cats) <= 4 or len(set(cats)) != len(cats):
            raise CorrectionError("Sélectionnez au moins une catégorie et au plus quatre.")
        if any(c not in taxonomy.categories for c in cats):
            raise CorrectionError("Une catégorie sélectionnée n'existe pas dans le référentiel.")
        if primary not in cats:
            raise CorrectionError("La catégorie principale doit faire partie des catégories sélectionnées.")
        if not isinstance(subs, list) or len(subs) > 6 or any(s not in taxonomy.sub_parent for s in subs):
            raise CorrectionError("Une sous-catégorie sélectionnée n'existe pas dans le référentiel (six au maximum).")
        if any(taxonomy.sub_parent[s] not in cats for s in subs):
            orphan = next(s for s in subs if taxonomy.sub_parent[s] not in cats)
            raise CorrectionError(f"La sous-catégorie « {taxonomy.sub_names.get(orphan, orphan)} » n'appartient à aucune "
                                  "catégorie sélectionnée.")
