"""Read-only view of the knowledge base used by the application (taxonomy, focus views, French labels)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

REVIEW_REASON_LABELS = {
    "AMBIGUOUS_REQUEST": "Demande ambiguë",
    "MULTIPLE_REQUESTS": "Plusieurs demandes",
    "MULTIPLE_DOSSIERS": "Plusieurs dossiers",
    "MISSING_CONTEXT": "Contexte manquant",
    "MISSING_ATTACHMENT": "Pièce jointe annoncée mais absente",
    "CONFLICTING_INFORMATION": "Informations contradictoires",
    "SUSPECTED_INSTRUCTION_IN_EMAIL": "Instruction suspecte dans l'e-mail",
    "UNCERTAIN_CATEGORY": "Catégorie incertaine",
    "CONTRACT_INVALID": "Réponse d'analyse invalide",
    "URGENCY_UNVERIFIED": "Urgence non vérifiée dans le texte",
    "URGENCY_CONTRADICTED": "Urgence contredite par le texte",
    "ACTION_UNKNOWN_WITHOUT_REASON": "Action à confirmer",
    "ANALYSIS_FAILED": "Échec de l'analyse automatique",
}
INTENT_LABELS = {
    "REQUEST_EXPERTISE": "Demande d'expertise", "REQUEST_VALIDATION": "Demande d'accord",
    "TRANSMIT_DOCUMENT": "Transmission de document", "REQUEST_DOCUMENT": "Demande de document",
    "REQUEST_PUBLICATION": "Demande de publication", "REQUEST_CORRECTION": "Demande de rectification",
    "REQUEST_STATUS": "Demande d'avancement", "REMINDER": "Relance", "COMPLAINT": "Réclamation",
    "CANCEL": "Annulation", "CONFIRMATION": "Confirmation", "INFORMATION": "Information",
    "DELIVERY_FAILURE": "Échec de distribution", "SECURITY_NOTIFICATION": "Notification de sécurité",
    "UNKNOWN": "Indéterminé",
}
TRIAGE_LABELS = {"A_TRAITER": "À traiter", "REPORTE": "Reporté", "TRIE": "Trié"}  # provisional (Q-31)


@dataclass(frozen=True)
class Taxonomy:
    categories: dict[str, dict]          # id -> {"name_fr", "kind", "subcategories": [{"id", "name_fr"}]}
    sub_parent: dict[str, str]
    sub_names: dict[str, str]
    focus: dict[str, dict] = field(default_factory=dict)  # view_id -> {"label_fr", "category_ids", "subcategory_ids"}
    priority_labels: dict[str, str] = field(default_factory=dict)
    version: str | None = None

    @property
    def category_ids(self) -> set[str]:
        return set(self.categories)


def load_taxonomy(taxonomy_path: Path, priority_rules_path: Path) -> Taxonomy:
    tax = json.loads(Path(taxonomy_path).read_text(encoding="utf-8"))
    categories = {c["id"]: {"name_fr": c["name_fr"], "kind": c.get("kind"),
                            "subcategories": [{"id": s["id"], "name_fr": s["name_fr"]} for s in c["subcategories"]]}
                  for c in tax["categories"]}
    sub_parent = {s["id"]: cid for cid, c in categories.items() for s in c["subcategories"]}
    sub_names = {s["id"]: s["name_fr"] for c in categories.values() for s in c["subcategories"]}
    focus = {v["view_id"]: {"label_fr": v["label_fr"], "category_ids": v["category_ids"],
                            "subcategory_ids": v["subcategory_ids"]}
             for v in tax.get("employee_focus_views", {}).get("views", [])}
    priority_labels = {"P1": "Urgent", "P2": "Important", "P3": "Normal", "P4": "Information"}
    try:
        rules = json.loads(Path(priority_rules_path).read_text(encoding="utf-8"))
        for level in rules.get("levels", []):
            if isinstance(level, dict) and level.get("level_id") in priority_labels and level.get("name_fr"):
                priority_labels[level["level_id"]] = level["name_fr"]
    except (OSError, ValueError):
        pass
    return Taxonomy(categories=categories, sub_parent=sub_parent, sub_names=sub_names, focus=focus,
                    priority_labels=priority_labels, version=tax.get("metadata", {}).get("version"))


@lru_cache
def cached_taxonomy(taxonomy_path: str, priority_rules_path: str) -> Taxonomy:
    return load_taxonomy(Path(taxonomy_path), Path(priority_rules_path))
