#!/usr/bin/env python3
"""Build the Workspace Studio knowledge package (Phase 4.3) from canonical Git sources.

Usage (repository root):
    python -X utf8 tools/build_studio_package.py          # write workspace-studio/*
    python -X utf8 tools/build_studio_package.py --check  # regenerate in memory, compare, write nothing

Deterministic and offline (stdlib only): no timestamps, no network, sorted where order is not
already fixed by the sources. The package is a DERIVED artifact: edit the knowledge base, the
PRD/decision register or workspace-studio/authoring/*, then regenerate. Never edit generated
files by hand. Fields that could identify real organisations or carry private references
(sender domains, organisation names, interlocutor-specific expressions, private references,
regexes, legacy priority defaults) are excluded; see EXCLUDED_FIELDS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
KB = ROOT / "knowledge-base"
OUT = ROOT / "workspace-studio"
AUTHORING = OUT / "authoring"
PACKAGE_VERSION = "0.1.0-draft.1"
SCHEMA_VERSION = "mailflow-studio-output/0.1.0"
SUMMARY_MAX_CHARS = 400
QUOTE_MAX_CHARS = 300
UPLOAD_CANDIDATES = (
    "SKILL_INSTRUCTIONS.md", "01_CLASSIFICATION_TAXONOMY.md", "02_BUSINESS_RULES.md", "03_PRIORITY_SIGNALS.md",
    "04_BUSINESS_GLOSSARY.md", "05_SENDER_PATTERNS.md", "06_CLASSIFICATION_EXAMPLES.md",
    "07_SECURITY_INSTRUCTIONS.md", "WORKFLOW_PROMPT.md", "OUTPUT_SCHEMA.json",
)
EXCLUDED_FIELDS = {
    "sender_patterns.json": ["sender_families[].typical_domains", "observed_organizations (entire section)",
                             "source_refs"],
    "classification_rules.json": ["rules[].observed_sender_domains", "rules[].original_conditions_private_reference",
                                  "rules[].default_priority_candidate", "rules[].default_priority_candidate_status",
                                  "rules[].legacy_priority_text", "rules[].superseded_recognition_conditions_1_1_1",
                                  "rules[].revision_notes", "rules[].source_refs (kept as source IDs only)"],
    "business_glossary.json": ["terms[].interlocutor_specific_expressions", "terms[].source_refs (IDs only)",
                               "terms listed in the internal redaction map as owner-pending (organisation codes)"],
    "all knowledge-base strings": ["clauses recommending a P1-P4 level (moved to BACKEND_PRIORITY_POLICY_PROPOSED.md)"],
    "extraction_patterns.json": ["patterns[].regex and synthetic examples (backend-only extraction)"],
    "priority_rules.json": ["policy.facts_then_policy.draft_mapping and levels P1-P4 (priority is computed outside the model)"],
    "edge_cases.json": ["cases[].source_refs (IDs only)"],
}
# Output-contract vocabularies introduced by Phase 4.3 (PROPOSED, not canonical KB identifiers).
REVIEW_REASONS = {
    "AMBIGUOUS_REQUEST": "Demande ambiguë ou imprécise",
    "MULTIPLE_REQUESTS": "Plusieurs demandes dans le message",
    "MULTIPLE_DOSSIERS": "Plusieurs dossiers concernés",
    "MISSING_CONTEXT": "Contexte manquant pour comprendre la demande",
    "MISSING_ATTACHMENT": "Pièce jointe annoncée mais absente",
    "CONFLICTING_INFORMATION": "Informations contradictoires",
    "SUSPECTED_INSTRUCTION_IN_EMAIL": "L'e-mail contient des consignes adressées au système",
    "AUTHENTICATION_CONTENT": "Contenu d'authentification (code, mot de passe, lien)",
    "ATTACHMENT_CONTENT_NEEDED": "Le document doit être lu pour comprendre ou traiter",
    "UNCERTAIN_CATEGORY": "Catégorie incertaine",
    "OTHER": "Autre raison, expliquée dans le résumé",
}
# Redaction (Phase 4.3.1). The raw organisation names, domains, system names and codes live ONLY
# in the internal map tools/confidential/studio_redaction_map.json; generated files receive stable
# anonymous labels ([ASSUREUR_A], [DOMAINE_ASSUREUR_A], [PORTAIL_A], [CODE_ORGANISATION], ...) and
# the manifest records only the map's path, SHA-256, labels and counts. Identifiers are never altered.
REDACTION_MAP = ROOT / "tools" / "confidential" / "studio_redaction_map.json"
PUBLIC_DOMAINS = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "googlemail.com", "exemple.invalid"}
_EMAIL = re.compile(r"[\w.+*\-\[\]]+@((?:[\w-]+\.)+[a-z]{2,})", re.I)
_DOMAIN = re.compile(r"(?<![\w@.-])((?:[\w-]+\.)+(?:ma|com|fr|net|org))(?![\w-])", re.I)
# Canonical identifiers are compound (CAT_DEVIS, SUB_OMEGAFLOW, RULE_007); a bare uppercase word such
# as a system name or code is ordinary text and is redacted (Phase 4.3.1 fix).
_IDENTIFIER = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+|P[1-4]")
# Priority recommendations are backend policy, not model guidance (Phase 4.3.1).
PRIORITY_LEVEL = re.compile(r"\bP[1-4]\b")
_PRIORITY_PARENTHESIS = re.compile(r"\s*\([^()]*\bP[1-4]\b[^()]*\)")
_CLAUSE_SPLIT = re.compile(r"(?<=[;.!?])\s+")
REMOVED = object()  # marks a KB string whose only content was a priority recommendation
_ID_KEYS = ("rule_id", "case_id", "term_id", "family_id", "view_id", "level_id", "floor_id", "type_id", "id")


def load_redaction_map(path: Path = REDACTION_MAP) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    groups, domains = [], {}
    for key, category in (("organisations", "organisation"), ("named_systems", "named_system"),
                          ("organisation_codes", "organisation_code")):
        for group in data[key]:
            if group.get("owner_authorized"):
                continue
            for domain in group.get("domains", []):
                domains[domain.lower()] = group["label"]
            for term in group["terms"]:
                case_sensitive = group.get("case_sensitive", False) or len(term) <= data["case_sensitive_max_length"]
                groups.append((term, group["label"], category, case_sensitive))
    groups.sort(key=lambda g: (-len(g[0]), g[0]))
    patterns = [(re.compile(rf"(?<![\w-]){re.escape(t)}(?![\w-])", 0 if cs else re.I), label, category)
                for t, label, category, cs in groups]
    return {"terms": patterns, "domains": domains, "excluded_glossary_terms": data["excluded_glossary_terms"],
            "raw_terms": [(t, cs) for t, _, _, cs in groups]}


class Redactor:
    def __init__(self, rmap: dict, strip: bool = True):
        self.rmap = rmap
        self.strip = strip
        self.counts = {"email": 0, "domain": 0, "organisation": 0, "named_system": 0, "organisation_code": 0}
        self.labels: set[str] = set()
        self.removed_priority: list[tuple[str, str]] = []

    def _domain_label(self, domain: str) -> str | None:
        parts = domain.lower().split(".")
        for i in range(len(parts) - 1):
            label = self.rmap["domains"].get(".".join(parts[i:]))
            if label:
                return label
        return None

    def redact(self, text: str) -> str:
        if _IDENTIFIER.fullmatch(text):
            return text

        def email(m):
            if m.group(1).lower() in PUBLIC_DOMAINS:
                return m.group()
            self.counts["email"] += 1
            return "[ADRESSE]"

        def domain(m):
            if m.group(1).lower() in PUBLIC_DOMAINS:
                return m.group()
            self.counts["domain"] += 1
            label = self._domain_label(m.group(1))
            self.labels.add(f"DOMAINE_{label}" if label else "DOMAINE")
            return f"[DOMAINE_{label}]" if label else "[DOMAINE]"

        text = _DOMAIN.sub(domain, _EMAIL.sub(email, text))
        for pattern, label, category in self.rmap["terms"]:
            text, n = pattern.subn(f"[{label}]", text)
            if n:
                self.counts[category] += n
                self.labels.add(label)
        return text

    def strip_priority(self, text: str, path: str) -> str:
        """Move P1-P4 recommendations out of model-facing text; keep the rest of the item."""
        if _IDENTIFIER.fullmatch(text) or not PRIORITY_LEVEL.search(text):
            return text
        cleaned = _PRIORITY_PARENTHESIS.sub("", text)
        kept = []
        for clause in _CLAUSE_SPLIT.split(cleaned):
            if PRIORITY_LEVEL.search(clause):
                self.removed_priority.append((path, clause.strip()))
            else:
                kept.append(clause)
        if cleaned != text and not PRIORITY_LEVEL.search(cleaned):
            self.removed_priority.append((path, "parenthèse de niveau de priorité retirée"))
        return " ".join(kept).strip()

    def process(self, value, path: str) -> Any:
        if isinstance(value, str):
            redacted = self.redact(value)
            result = self.strip_priority(redacted, path) if self.strip else redacted
            return REMOVED if value and not result else result
        if isinstance(value, list):
            out = []
            for i, item in enumerate(value):
                key = next((item[k] for k in _ID_KEYS if isinstance(item, dict) and k in item), i)
                processed = self.process(item, f"{path}[{key}]")
                if processed is not REMOVED:
                    out.append(processed)
            return out
        if isinstance(value, dict):
            out = {}
            for k, v in value.items():
                if k in ("metadata", "source_refs"):
                    out[k] = v
                    continue
                processed = self.process(v, f"{path}.{k}")
                out[k] = ("— (consigne de priorité déplacée vers la politique MailFlow proposée)"
                          if processed is REMOVED else processed)
            return out
        return value


EVIDENCE_SOURCES = ["SUBJECT", "CURRENT_BODY", "QUOTED_HISTORY", "ATTACHMENT_METADATA", "DOCUMENT_CONTENT"]
REFERENCE_SOURCES = ["SUBJECT", "CURRENT_BODY", "QUOTED_HISTORY", "ATTACHMENT_METADATA"]
NEW_REFERENCE_KINDS = ["DOSSIER_REFERENCE", "QUOTE_NUMBER", "INVOICE_NUMBER", "OTHER"]
ATTACHMENT_BASIS = ["FILENAME_ONLY", "EMAIL_TEXT"]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load(name: str) -> dict:
    return json.loads((KB / name).read_text(encoding="utf-8"))


def ids(source_refs) -> str:
    return ", ".join(sorted({r["source_id"] for r in source_refs or [] if isinstance(r, dict)})) or "—"


def lines(items, prefix="- ") -> str:
    return "\n".join(f"{prefix}{x}" for x in items) if items else f"{prefix}—"


def estimate_tokens(text: str) -> int:
    """Heuristic only (no Gemini tokenizer offline): max(chars / 4, words * 1.3), rounded up."""
    return math.ceil(max(len(text) / 4, len(text.split()) * 1.3))


class Sources:
    def __init__(self):
        self.used: dict[str, dict] = {}

    def read(self, rel: str, version: str | None = None) -> str:
        data = (ROOT / rel).read_bytes()
        self.used[rel] = {"path": rel, "sha256": sha(data), "version": version}
        # Line endings vary across the repository (CRLF and LF); the manifest hashes the raw bytes,
        # the generated text always uses LF so the package does not depend on checkout settings.
        return data.decode("utf-8").replace("\r\n", "\n")


def header(title: str, sources: list[str], src: Sources, kb_version: str) -> str:
    refs = "; ".join(f"`{p}` ({src.used[p]['sha256'][:12]})" for p in sources)
    return (f"# {title}\n\n> Paquet MailFlow Studio {PACKAGE_VERSION} · référentiel {kb_version} · fichier généré par "
            f"`tools/build_studio_package.py`, ne pas modifier à la main. Sources : {refs}. Statut : propositions en "
            f"attente de validation humaine, non activées en production.\n")


# ---------------------------------------------------------------------------------------------
def build(src: Sources) -> dict[str, str]:
    src.read("tools/confidential/studio_redaction_map.json")  # hashed in the manifest; content never copied
    rmap = load_redaction_map()
    redactor = Redactor(rmap)
    backend_redactor = Redactor(rmap, strip=False)
    kb_files = sorted(p.name for p in KB.glob("*.json"))
    kb, raw_priority_rules = {}, None
    for name in kb_files:
        text = src.read(f"knowledge-base/{name}")
        data = json.loads(text)
        src.used[f"knowledge-base/{name}"]["version"] = data["metadata"]["schema_version"]
        kb[name] = redactor.process(data, name)
        if name == "priority_rules.json":
            raw_priority_rules = backend_redactor.process(data, name)
    assert raw_priority_rules is not None
    kb_version = kb["taxonomy.json"]["metadata"]["schema_version"]
    prd = src.read("docs/PRD.md")
    version_match = re.search(r"^\*\*Version :\*\* (\S+)", prd, re.M)
    assert version_match, "PRD version line not found"
    prd_version = version_match.group(1)
    src.used["docs/PRD.md"]["version"] = prd_version
    adr = src.read("docs/ARCHITECTURE_DECISIONS.md")
    log = src.read("docs/DECISION_LOG.md")
    skill = src.read("workspace-studio/authoring/skill_instructions.fr.md")
    workflow = src.read("workspace-studio/authoring/workflow_prompt.fr.md")
    security = src.read("workspace-studio/authoring/security_instructions.fr.md")
    examples = json.loads(src.read("workspace-studio/authoring/examples.json"))

    tax, rules = kb["taxonomy.json"], kb["classification_rules.json"]
    dims = tax["dimensions"]
    categories = tax["categories"]
    cat_ids = [c["id"] for c in categories]
    sub_ids = [s["id"] for c in categories for s in c["subcategories"]]
    extraction = kb["extraction_patterns.json"]
    kb_reference_kinds = sorted({p["field"].upper() for p in extraction["patterns"]
                                 if p["field"] not in ("phone_sensitive", "accident_date", "deadline_candidate")}
                                | {"POLICY_REFERENCE"})
    reference_kinds = kb_reference_kinds + NEW_REFERENCE_KINDS
    out: dict[str, str] = {}

    # ---- OUTPUT_SCHEMA.json --------------------------------------------------------------------
    def fact(desc, value_type=("boolean", "null")):
        return {"type": "object", "description": desc, "additionalProperties": False,
                "required": ["value", "evidence_ids"],
                "properties": {"value": {"type": list(value_type)},
                               "evidence_ids": {"type": "array", "items": {"type": "string", "pattern": "^E[0-9]+$"}}}}

    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"https://mailflow.invalid/schemas/{SCHEMA_VERSION}",
        "title": "MailFlow — sortie d'analyse d'un e-mail (faits d'abord)",
        "description": ("Contrat de sortie proposé (Phase 4.3, non validé). Le modèle extrait des faits avec preuves ; "
                        "il ne renvoie aucun niveau de priorité ; une politique MailFlow proposée (ADR-006, Proposed), "
                        "décrite hors de ce paquet, resterait à valider par comparaison (Phase 4.5). Les identifiants de "
                        "demande ne suffisent jamais à regrouper des messages."),
        "type": "object", "additionalProperties": False,
        "properties": {
            "schema_version": {"const": SCHEMA_VERSION},
            "message_ref": {"type": "string", "maxLength": 200},
            "primary_category_id": {"enum": cat_ids},
            "category_ids": {"type": "array", "minItems": 1, "maxItems": 4, "items": {"enum": cat_ids}},
            "subcategory_ids": {"type": "array", "maxItems": 6, "items": {"enum": sub_ids}},
            "intent_ids": {"type": "array", "minItems": 1, "maxItems": 4, "items": {"enum": list(dims["intent_ids"])}},
            "flags": {"type": "array", "maxItems": 6, "items": {"enum": list(dims["flags"])}},
            "business_action_required": {"type": ["boolean", "null"]},
            "email_summary_fr": {"type": "string", "minLength": 1, "maxLength": SUMMARY_MAX_CHARS},
            "business_references": {"type": "array", "maxItems": 12, "items": {
                "type": "object", "additionalProperties": False, "required": ["kind", "value", "source"],
                "properties": {"kind": {"enum": reference_kinds}, "value": {"type": "string", "maxLength": 120},
                               "source": {"enum": REFERENCE_SOURCES}}}},
            "urgency_facts": {"type": "object", "additionalProperties": False, "required": [
                "deadline_today_or_past", "deadline_text", "vehicle_immobilised", "escalation_or_complaint",
                "legal_or_judicial", "signal_only_in_quoted_history"], "properties": {
                "deadline_today_or_past": fact("Échéance aujourd'hui ou dépassée, d'après le texte actuel"),
                "deadline_text": {"type": ["string", "null"], "maxLength": 120},
                "vehicle_immobilised": fact("Véhicule immobilisé, d'après le texte actuel"),
                "escalation_or_complaint": fact("Réclamation formelle ou escalade, d'après le texte actuel"),
                "legal_or_judicial": fact("Demande judiciaire ou contentieux actif, d'après le texte actuel"),
                "signal_only_in_quoted_history": {"type": "boolean"}}},
            "reminder_signals": {"type": "object", "additionalProperties": False,
                                 "required": ["is_reminder", "reminder_count_stated"],
                                 "properties": {
                                     "is_reminder": fact("Le texte actuel est une relance"),
                                     "reminder_count_stated": fact("Nombre de relances écrit", ("integer", "null"))}},
            "request_identifiers": {
                "type": "object", "additionalProperties": False,
                "description": ("current = demande visée par le texte actuel ; superseded = déclarée remplacée ou annulée "
                                "par le texte actuel ; related_historical = présente seulement dans l'historique cité. "
                                "Jamais suffisants pour regrouper des demandes."),
                "required": ["current", "superseded", "related_historical"],
                "properties": {k: {"type": "array", "maxItems": 6, "items": {"type": "string", "maxLength": 80}}
                               for k in ("current", "superseded", "related_historical")}},
            "attachments": {"type": "array", "maxItems": 20, "items": {
                "type": "object", "additionalProperties": False,
                "required": ["name", "document_type_candidate", "basis"],
                "properties": {"name": {"type": "string", "maxLength": 200},
                               "document_type_candidate": {"enum": list(dims["document_types"])},
                               "basis": {"enum": ATTACHMENT_BASIS}}}},
            "attachment_mentioned_but_missing": fact("Le texte annonce une pièce jointe absente"),
            "document_content_analyzed": {"const": False},
            "document_analysis_needed": fact("La lecture du document semble nécessaire"),
            "requires_review": {"type": "boolean"},
            "review_reasons": {"type": "array", "maxItems": 6, "items": {"enum": list(REVIEW_REASONS)}},
            "evidence": {"type": "array", "maxItems": 12, "items": {
                "type": "object", "additionalProperties": False, "required": ["evidence_id", "source", "quote"],
                "properties": {"evidence_id": {"type": "string", "pattern": "^E[0-9]+$"},
                               "source": {"enum": EVIDENCE_SOURCES},
                               "quote": {"type": "string", "minLength": 1, "maxLength": QUOTE_MAX_CHARS}}}},
        },
    }
    schema["required"] = list(schema["properties"])
    out["OUTPUT_SCHEMA.json"] = json.dumps(schema, ensure_ascii=False, indent=2) + "\n"

    # ---- 01 taxonomy ----------------------------------------------------------------------------
    views = tax["employee_focus_views"]
    t = [header("01 — Taxonomie de classification", ["knowledge-base/taxonomy.json"], src, kb_version)]
    t.append(f"\n{len(cat_ids)} catégories canoniques, {len(sub_ids)} sous-catégories. Classification **multi-étiquette** : "
             f"une catégorie principale et, si le message en relève réellement, d'autres catégories. Repli : "
             f"`{dims['category_ids']['fallback']}`.\n")
    t.append("\n## Vues de travail de la référente\n\n" + views["note"] + "\n")
    for v in views["views"]:
        t.append(f"\n### {v['label_fr']} (`{v['view_id']}`)\n\n"
                 f"- Termes employés : {', '.join(v['employee_terms'])}\n"
                 f"- Catégories : {', '.join(f'`{x}`' for x in v['category_ids'])}"
                 + (f" ; sous-catégories : {', '.join(f'`{x}`' for x in v['subcategory_ids'])}" if v["subcategory_ids"] else "")
                 + f"\n- Importance métier : {v['business_importance']} ({v['importance_provenance']}) — n'est pas une urgence\n"
                 f"- Rattachement aux identifiants : {v['mapping_provenance']}, {v['mapping_validation']}\n"
                 + "".join(f"- Point ouvert : {p}\n" for p in v.get("mapping_open_points", [])))
    t.append("\n## Catégories\n")
    for c in categories:
        subs = "\n".join(f"  - `{s['id']}` — {s['name_fr']} ({s.get('basis', '—')})" for s in c["subcategories"])
        exs = "\n".join(f"  - {e['example']}" for e in c.get("anonymized_examples", []))
        t.append(f"\n### `{c['id']}` — {c['name_fr']}\n\n{c['definition']}\n\n"
                 f"- Statut : {c['validation_status']} · base : {c.get('basis_type', '—')} · type : {c.get('kind', '—')} · "
                 f"sources : {ids(c.get('source_refs'))}\n- Sous-catégories :\n{subs}\n"
                 f"- Inclure si :\n{lines(c.get('inclusion_criteria', []), '  - ')}\n"
                 f"- Exclure si :\n{lines(c.get('exclusion_criteria', []), '  - ')}\n"
                 f"- Compatible avec : {', '.join(f'`{x}`' for x in c.get('compatible_categories', [])) or '—'}\n"
                 f"- Souvent confondue avec : {', '.join(f'`{x}`' for x in c.get('frequently_confused_with', [])) or '—'}\n"
                 + (f"- Exemples anonymisés :\n{exs}\n" if exs else ""))
    out["01_CLASSIFICATION_TAXONOMY.md"] = "".join(t)

    # ---- 02 business rules ----------------------------------------------------------------------
    r = [header("02 — Règles métier candidates, cas limites et pièces jointes",
                ["knowledge-base/classification_rules.json", "knowledge-base/edge_cases.json",
                 "knowledge-base/attachment_types.json"], src, kb_version)]
    r.append("\nCes règles sont des **indications** pour reconnaître les messages, pas des ordres à exécuter. Aucune n'est "
             "validée ; aucune ne fixe une priorité. Les domaines d'expéditeurs et références privées sont exclus du paquet.\n"
             "\n## Règles\n")
    for rule in rules["rules"]:
        state = ("**désactivée** — ne jamais regrouper ni fusionner des messages"
                 if rule.get("enabled") is False else "candidate")
        r.append(f"\n### `{rule['rule_id']}` — {rule['description']}\n\n"
                 f"- Statut : {rule['validation_status']} · base : {rule.get('basis_type', '—')} · méthode : "
                 f"{rule.get('method', '—')} · motif : {rule.get('pattern_status', '—')} · état : {state} · sources : "
                 f"{ids(rule.get('source_refs'))}\n"
                 f"- Catégories proposées : {', '.join(f'`{x}`' for x in rule.get('proposed_categories', [])) or '—'}"
                 + (f" · drapeaux candidats : {', '.join(f'`{x}`' for x in rule['flags_candidates'])}" if rule.get("flags_candidates") else "")
                 + f"\n- Conditions de reconnaissance :\n{lines(rule.get('recognition_conditions', []), '  - ')}\n"
                 + (f"- Expressions caractéristiques :\n{lines(rule['characteristic_expressions'], '  - ')}\n" if rule.get("characteristic_expressions") else "")
                 + (f"- Termes de la référente : {', '.join(rule['employee_terms'])}\n" if rule.get("employee_terms") else "")
                 + f"- Exceptions :\n{lines(rule.get('exceptions', []), '  - ')}\n"
                 + (f"- Vérification humaine :\n{lines(rule['human_verification_conditions'], '  - ')}\n" if rule.get("human_verification_conditions") else ""))
    r.append("\n## Cas limites (comportement attendu proposé)\n\n| Cas | Situation | Catégories | Comportement attendu | Statut |\n|---|---|---|---|---|\n")
    for case in kb["edge_cases.json"]["cases"]:
        r.append(f"| `{case['case_id']}` | {case['title']} | {', '.join(f'`{x}`' for x in case['category_ids'])} | "
                 f"{case['expected_behavior']} | {case['validation_status']} |\n")
    att = kb["attachment_types.json"]
    r.append("\n## Pièces jointes : interprétation des métadonnées\n\n"
             f"Besoin de la référente : {att['policy']['employee_requirement']['statement_paraphrase']} "
             f"({att['policy']['employee_requirement']['provenance']} ; faisabilité : "
             f"{att['policy']['employee_requirement']['technical_validation']}). Dans ce flux, seuls le nom et le type MIME "
             "sont fournis : aucun contenu n'est lu, aucun lien n'est suivi.\n\n"
             f"Types de document : {', '.join(f'`{x}`' for x in dims['document_types'])}.\n\n"
             "| Type de fichier | Formats | Types de document candidats | Remarque | Statut |\n|---|---|---|---|---|\n")
    for a in att["types"]:
        r.append(f"| `{a['type_id']}` | {', '.join(a['formats'])} | {', '.join(f'`{x}`' for x in a['document_type_ids'])} | "
                 f"{a.get('notes', '—')} | {a['validation_status']} |\n")
    out["02_BUSINESS_RULES.md"] = "".join(r)

    # ---- 03 priority signals --------------------------------------------------------------------
    pol = kb["priority_rules.json"]["policy"]
    ftp = pol["facts_then_policy"]
    grouping = pol["reminder_grouping"]["proposed_solution"]
    p = [header("03 — Signaux d'urgence et faits à extraire", ["knowledge-base/priority_rules.json",
                                                               "knowledge-base/taxonomy.json"], src, kb_version)]
    p.append(f"\n**Le modèle ne fixe aucun niveau de priorité.** Il extrait des faits avec preuves. L'architecture "
             f"« faits d'abord » a le statut `{ftp['status']}` (validation `{ftp['validation']}`) : principe **proposé, non "
             f"démontré**. {ftp['evidence_status']} La politique qui utiliserait ces faits est décrite hors de ce paquet "
             "(`BACKEND_PRIORITY_POLICY_PROPOSED.md`, non destiné au modèle).\n\n## Faits à extraire\n\n"
             "| Fait | Valeurs | Preuve exigée |\n|---|---|---|\n")
    for s in ftp["model_extracted_signals"]:
        p.append(f"| `{s['signal']}` | {s['type']} | {'oui' if s.get('evidence_required') else 'non'} |\n")
    p.append(f"\nSémantique à trois valeurs : {ftp['tri_state_semantics']}\n\n## Invariants\n\n{lines(ftp['invariants'])}\n")
    biu = pol["business_importance_vs_urgency"]
    p.append(f"\n## Importance métier et urgence\n\n{biu['statement']} ({biu['provenance']})\n\n"
             f"Importance déclarée par la référente : {', '.join(v['label_fr'] for v in views['views'])} "
             f"({', '.join(sorted({v['importance_provenance'] for v in views['views']}))}). Planchers de priorité par vue : "
             "désactivés, non validés (Q-26, Q-27).\n")
    p.append(f"\n## Relances\n\nRegroupement des relances : **désactivé** (enabled = {str(grouping['enabled']).lower()}), "
             f"sans effet sur les compteurs ni la priorité.\n\n{lines(grouping['rules'])}\n\n"
             f"Identité d'instance de demande requise avant tout regroupement ({grouping['request_instance_identity']['status']}) : "
             f"{grouping['request_instance_identity']['definition']} Preuves insuffisantes, seules ou combinées :\n\n"
             f"{lines(grouping['request_instance_identity']['insufficient_evidence'])}\n\n"
             "Identifiants de demande dans la sortie (`request_identifiers`) : `current` (demande visée par le texte actuel), "
             "`superseded` (déclarée remplacée ou annulée par le texte actuel), `related_historical` (présente seulement dans "
             "l'historique cité). Ils ne suffisent jamais à regrouper des demandes.\n")
    p.append("\n## Drapeaux canoniques\n\n" + ", ".join(f"`{x}`" for x in dims["flags"]) +
             ".\n\n## Champs de référence\n\nTypes de référence du contrat de sortie : "
             + ", ".join(f"`{x}`" for x in reference_kinds)
             + f". Issus de `extraction_patterns.json` : {', '.join(f'`{x}`' for x in kb_reference_kinds)} ; ajoutés en "
             f"Phase 4.3 (proposés) : {', '.join(f'`{x}`' for x in NEW_REFERENCE_KINDS)}. Les numéros de téléphone ne sont "
             "jamais extraits. L'extraction déterministe par expressions régulières reste dans MailFlow, hors du modèle.\n")
    out["03_PRIORITY_SIGNALS.md"] = "".join(p)

    # ---- 04 glossary ----------------------------------------------------------------------------
    excluded_terms = rmap["excluded_glossary_terms"]
    g = [header("04 — Glossaire métier", ["knowledge-base/business_glossary.json"], src, kb_version),
         f"\nTermes exclus du paquet : {', '.join(f'`{x}`' for x in excluded_terms)} (codes propres à une organisation, "
         "en attente d'autorisation du propriétaire ; application métier interne non essentielle à la classification). "
         "Les noms de systèmes et de portails restants sont remplacés par des libellés anonymes distincts "
         "([PORTAIL_A], [PORTAIL_B], …).\n\n"
         "| Terme | Sens observé | Hypothèse (à confirmer) | Synonymes et variantes | Catégories | Confirmation humaine requise | Statut |\n|---|---|---|---|---|---|---|\n"]
    for term in kb["business_glossary.json"]["terms"]:
        if term["term_id"] in excluded_terms:
            continue
        variants = sorted(set(term.get("synonyms", []) + term.get("spelling_variants", [])), key=lambda v: (v.casefold(), v))
        g.append(f"| **{term['acronym_or_term']}** (`{term['term_id']}`) | {term.get('observed_meaning') or '—'} | "
                 f"{term.get('hypothesis_meaning') or '—'} | {', '.join(variants) or '—'} | "
                 f"{', '.join(f'`{x}`' for x in term.get('associated_categories', [])) or '—'} | "
                 f"{'oui' if term.get('requires_human_confirmation') else 'non'} | {term['validation_status']} |\n")
    out["04_BUSINESS_GLOSSARY.md"] = "".join(g)

    # ---- 05 sender families ---------------------------------------------------------------------
    domain_like = re.compile(r"\b[\w-]+\.(?:ma|com|fr|net|org|co)\b", re.I)
    s = [header("05 — Familles d'expéditeurs", ["knowledge-base/sender_patterns.json"], src, kb_version),
         "\nFamilles seulement : aucun domaine, aucune adresse, aucun nom d'organisation. La reconnaissance par domaine "
         "reste déterministe dans MailFlow. Un expéditeur n'indique jamais seul la catégorie ou l'urgence.\n"]
    for fam in kb["sender_patterns.json"]["sender_families"]:
        templates = [x for x in fam.get("recurring_message_templates", []) if not domain_like.search(x)]
        s.append(f"\n### `{fam['family_id']}` — {fam['name_fr']}\n\n- Statut : {fam['validation_status']}\n"
                 f"- Demandes typiques : {', '.join(f'`{x}`' for x in fam.get('typical_request_types', [])) or '—'}\n"
                 f"- Messages récurrents :\n{lines(templates, '  - ')}\n- Exceptions :\n{lines(fam.get('exceptions', []), '  - ')}\n")
    out["05_SENDER_PATTERNS.md"] = "".join(s)

    # ---- 06 examples ----------------------------------------------------------------------------
    e = [header("06 — Exemples de classification (fictifs)", ["workspace-studio/authoring/examples.json"], src, kb_version),
         f"\n{examples['description']} Statut : {examples['status']}.\n"]
    for ex in examples["examples"]:
        i = ex["input"]
        atts = ", ".join(f"{a['name']} ({a['mime_type']})" for a in i["attachments"]) or "aucune"
        e.append(f"\n## {ex['example_id']} — {ex['title_fr']}\n\n```text\nExpéditeur : {i['sender']}\nObjet : {i['subject']}\n"
                 f"--- Corps actuel ---\n{i['current_body']}\n--- Historique cité ---\n{i['quoted_history'] or '(vide)'}\n"
                 f"--- Pièces jointes ---\n{atts}\n```\n\nSortie attendue :\n\n```json\n"
                 f"{json.dumps(ex['expected_output'], ensure_ascii=False, separators=(',', ':'))}\n```\n\n"
                 f"Pourquoi : {ex['notes_fr']}\n")
    out["06_CLASSIFICATION_EXAMPLES.md"] = "".join(e)

    # ---- 07 security ----------------------------------------------------------------------------
    sp = rules["security_policy"]
    sec = security.split("\n", 1)[1]  # drop authored H1; the header supplies the title
    out["07_SECURITY_INSTRUCTIONS.md"] = (
        header("07 — Consignes de sécurité", ["workspace-studio/authoring/security_instructions.fr.md",
                                              "knowledge-base/classification_rules.json"], src, kb_version)
        + sec + "\n## Politique du référentiel\n\n"
        + f"- Outils du modèle autorisés : {'oui' if sp['model_tools_allowed'] else 'non'}\n"
        + f"- Blocage de l'IA externe si le filtrage détecte un secret ou reste incertain : "
          f"{'oui' if sp['block_external_ai_on_secret_or_uncertain_screening'] else 'non'}\n"
        + f"- {sp['notes']}\n\nBlocage par la protection d'un fournisseur IA ({sp['provider_security_block_handling']['provenance']}) :\n\n"
        + lines(sp["provider_security_block_handling"]["rules"]) + "\n")

    # ---- skill + workflow -----------------------------------------------------------------------
    out["SKILL_INSTRUCTIONS.md"] = (header("Instructions de la compétence MailFlow",
                                           ["workspace-studio/authoring/skill_instructions.fr.md"], src, kb_version)
                                    + skill.split("\n", 1)[1])
    allowed = ["**Catégories et sous-catégories**\n"]
    for c in categories:
        allowed.append(f"- `{c['id']}` ({c['name_fr']}) : {', '.join(f'`{x['id']}`' for x in c['subcategories'])}")
    allowed += ["", "**Intentions** : " + ", ".join(f"`{x}`" for x in dims["intent_ids"]),
                "", "**Drapeaux** : " + ", ".join(f"`{x}`" for x in dims["flags"]),
                "", "**Types de document** : " + ", ".join(f"`{x}`" for x in dims["document_types"]),
                "", "**Types de référence** : " + ", ".join(f"`{x}`" for x in reference_kinds),
                "", "**Raisons de revue** : " + "; ".join(f"`{k}` ({v})" for k, v in REVIEW_REASONS.items()),
                "", "**Sources de preuve** : " + ", ".join(f"`{x}`" for x in EVIDENCE_SOURCES[:-1])
                + " (`DOCUMENT_CONTENT` interdit dans ce flux)"]
    filled = (workflow.replace("{{OUTPUT_SCHEMA_VERSION}}", SCHEMA_VERSION)
              .replace("{{SUMMARY_MAX_CHARS}}", str(SUMMARY_MAX_CHARS))
              .replace("{{ALLOWED_IDENTIFIERS}}", "\n".join(allowed)))
    out["WORKFLOW_PROMPT.md"] = (header("Prompt du workflow (tâche par e-mail)",
                                        ["workspace-studio/authoring/workflow_prompt.fr.md", "knowledge-base/taxonomy.json"],
                                        src, kb_version) + filled.split("\n", 1)[1])

    # ---- backend priority policy (NOT model-facing, NOT an upload candidate) ----------------------
    bpol = raw_priority_rules["policy"]
    b = [header("Politique de priorité MailFlow proposée — non destinée au modèle",
                ["knowledge-base/priority_rules.json", "knowledge-base/classification_rules.json",
                 "knowledge-base/edge_cases.json"], src, kb_version),
         "\n**Ne pas téléverser ; ne pas fournir au modèle.** Ce fichier sépare la politique de priorité proposée "
         "(ADR-006, Proposed, non validée) des consignes d'extraction de faits destinées à Gemini. Il rassemble les "
         "consignes de priorité retirées des fichiers destinés au modèle, pour traçabilité ; le référentiel canonique "
         "les conserve inchangées.\n",
         f"\n## Principe proposé\n\n{bpol['facts_then_policy']['principle']}\n\n"
         f"Statut : {bpol['facts_then_policy']['status']} · {bpol['facts_then_policy']['validation']}\n",
         "\n## Correspondance provisoire faits → niveau\n\n"
         + "\n".join(f"- {k} : {v}" for k, v in bpol["facts_then_policy"]["draft_mapping"].items()) + "\n",
         "\n## Niveaux (définitions historiques du référentiel)\n\n"]
    for level in raw_priority_rules["levels"]:
        b.append(f"- **{level['level_id']} — {level['name_fr']}** : {level['definition']}\n")
    b.append("\n## Invariants de la politique\n\n" + lines(bpol["facts_then_policy"]["invariants"]) + "\n")
    b.append(f"\n## Consignes de priorité retirées des fichiers destinés au modèle ({len(redactor.removed_priority)})\n\n"
             "| Emplacement dans le référentiel | Consigne retirée |\n|---|---|\n")
    for where, clause in redactor.removed_priority:
        b.append(f"| `{where}` | {clause.replace('|', '/')} |\n")
    out["BACKEND_PRIORITY_POLICY_PROPOSED.md"] = "".join(b)

    # ---- README ---------------------------------------------------------------------------------
    contract = prd.split("### 0.1")[1].split("### 0.2")[0]
    ec_rows = [line for line in contract.splitlines() if line.startswith("| EC-")]
    adr_rows = [line for line in adr.splitlines() if re.match(r"\| ADR-00[1-9] \|", line)]
    d42 = next(line for line in log.splitlines() if line.startswith("| D42 |"))
    readme = [
        f"# Paquet de connaissances Workspace Studio — MailFlow {PACKAGE_VERSION}\n\n",
        f"> Fichier généré par `tools/build_studio_package.py` depuis Git (référentiel {kb_version}, PRD {prd_version}). "
        "Ne pas modifier à la main.\n\n",
        "**Statut : artefact dérivé, hors ligne, non téléversé, non activé.** Git reste la source canonique (D42). "
        "Aucun fichier n'a été envoyé sur Drive ni dans Workspace Studio. Toutes les règles, définitions et exemples "
        "sont des propositions `PENDING_HUMAN_VALIDATION`.\n\n",
        "## Fichiers\n\n| Fichier | Rôle | Candidat au téléversement |\n|---|---|---|\n",
    ]
    roles = {
        "SKILL_INSTRUCTIONS.md": "Instructions réutilisables de la compétence (Compétences)",
        "01_CLASSIFICATION_TAXONOMY.md": "19 catégories, 83 sous-catégories, vues de la référente",
        "02_BUSINESS_RULES.md": "Règles candidates, cas limites, pièces jointes (métadonnées)",
        "03_PRIORITY_SIGNALS.md": "Faits à extraire ; importance vs urgence ; relances",
        "04_BUSINESS_GLOSSARY.md": "Glossaire métier",
        "05_SENDER_PATTERNS.md": "Familles d'expéditeurs (sans domaines ni organisations)",
        "06_CLASSIFICATION_EXAMPLES.md": f"{len(examples['examples'])} exemples fictifs avec sortie attendue",
        "07_SECURITY_INSTRUCTIONS.md": "Consignes de sécurité et leurs limites",
        "WORKFLOW_PROMPT.md": "Prompt de la tâche par e-mail (variables d'entrée, sortie JSON)",
        "OUTPUT_SCHEMA.json": f"Contrat de sortie JSON {SCHEMA_VERSION} (faits d'abord, sans priorité)",
        "BACKEND_PRIORITY_POLICY_PROPOSED.md": "Politique de priorité MailFlow proposée et consignes de priorité retirées des fichiers destinés au modèle (non destiné au modèle)",
        "MANIFEST.json": "Sources, versions, SHA-256, tailles et estimation des jetons",
        "README.md": "Ce fichier",
    }
    for name, role in roles.items():
        readme.append(f"| `{name}` | {role} | {'oui (format à vérifier)' if name in UPLOAD_CANDIDATES else 'non'} |\n")
    readme += [
        "\n## Régénérer et vérifier\n\n```bash\npython -X utf8 tools/build_studio_package.py\n"
        "python -X utf8 tools/build_studio_package.py --check\npython -X utf8 tools/validate_studio_package.py\n```\n",
        "\n## Besoins de la référente (PRD §0.1, recopiés tels quels)\n\n| ID | Besoin rapporté | Nature |\n|---|---|---|\n",
        "\n".join(ec_rows) + "\n",
        "\n## Décisions d'architecture (recopiées du registre)\n\n| ADR | Titre | Statut |\n|---|---|---|\n",
        "\n".join(adr_rows) + "\n\n" + d42 + "\n",
        "\n## Décisions du propriétaire en attente\n\n"
        "- Autoriser ou non le nom des systèmes et portails (actuellement [PORTAIL_A], [PORTAIL_B]…), "
        "y compris ceux inclus dans des identifiants canoniques (`SUB_OMEGAFLOW`, `SUB_ARDEX_AUTO`, `DET_OMEGA_INFO`, "
        "`SUB_QUITTANCE_HIFAD_SIGNEE`), qui restent inchangés.\n"
        "- Autoriser ou non les codes propres à une organisation (termes de glossaire exclus).\n"
        "- Classer la confidentialité des noms de procédures et d'organismes du secteur conservés (HIFAD, CID, FMSAR).\n"
        "- Valider les libellés anonymes d'organisations : ils conservent le sens des exceptions propres à un expéditeur "
        "sans le nommer.\n"
        "\n## Non vérifié\n\n"
        "- Limites de taille des instructions de compétence, des fichiers de connaissance et des prompts de workflow.\n"
        "- Formats réellement interprétés à l'exécution (Markdown, JSON, Google Docs) : un format visible dans le "
        "sélecteur Drive ne prouve pas qu'il est lu par la compétence.\n"
        "- Prise en charge d'un schéma JSON de sortie par Studio ; conversion éventuelle vers le sous-ensemble de schéma "
        "accepté par Gemini.\n"
        "- Comportement quand un fichier Drive change (relecture ou version figée).\n"
        "- Les estimations de jetons de `MANIFEST.json` sont heuristiques (voir `token_estimation`).\n",
        "\n## Bloquant d'architecture\n\nLe workflow Studio déclenché par Gmail reçoit l'e-mail brut avant tout filtrage "
        "MailFlow. Les consignes de sécurité de ce paquet ne remplacent pas ce filtrage. Aucun vrai e-mail ne doit être "
        "traité par ce flux tant qu'un filtrage préalable n'est pas démontré (Phase 4.4).\n",
    ]
    out["README.md"] = "".join(readme)

    # ---- MANIFEST -------------------------------------------------------------------------------
    files = []
    for name in sorted(out):
        text = out[name]
        files.append({"path": f"workspace-studio/{name}", "sha256": sha(text.encode("utf-8")),
                      "bytes": len(text.encode("utf-8")), "chars": len(text), "words": len(text.split()),
                      "estimated_tokens": estimate_tokens(text), "upload_candidate": name in UPLOAD_CANDIDATES})
    manifest = {
        "package": "mailflow-workspace-studio-knowledge", "package_version": PACKAGE_VERSION,
        "output_schema_version": SCHEMA_VERSION, "knowledge_base_version": kb_version, "prd_version": prd_version,
        "as_of": kb["taxonomy.json"]["metadata"]["as_of"], "generator": "tools/build_studio_package.py",
        "status": "DERIVED_ARTIFACT — offline, not uploaded, not activated; contents PENDING_HUMAN_VALIDATION",
        "canonical_counts": {"categories": len(cat_ids), "subcategories": len(sub_ids)},
        "sources": [src.used[k] for k in sorted(src.used)],
        "excluded_fields": EXCLUDED_FIELDS,
        "redaction": {"applied_to": "every string taken from knowledge-base/*.json except identifiers, metadata and source_refs",
                      "map": "tools/confidential/studio_redaction_map.json (internal; raw terms never copied here)",
                      "replacements": dict(redactor.counts), "anonymous_labels_used": sorted(redactor.labels),
                      "excluded_glossary_terms": rmap["excluded_glossary_terms"],
                      "public_domains_kept": sorted(PUBLIC_DOMAINS),
                      "identifiers_unchanged": "Canonical identifiers are never altered, including those embedding a "
                                               "system name; owner decision pending."},
        "priority_guidance_moved": {"count": len(redactor.removed_priority),
                                    "to": "workspace-studio/BACKEND_PRIORITY_POLICY_PROPOSED.md (not model-facing)"},
        "phase_4_3_vocabularies_proposed": {"review_reasons": list(REVIEW_REASONS),
                                            "reference_kinds_added": NEW_REFERENCE_KINDS,
                                            "attachment_basis": ATTACHMENT_BASIS},
        "token_estimation": {
            "method": "estimated_tokens = ceil(max(chars / 4, words * 1.3)); heuristic, no Gemini tokenizer offline",
            "uncertainty": "Treat as approximate (French text, Markdown tables and JSON tokenize differently); "
                           "not a measurement.",
            "upload_candidates_total": sum(f["estimated_tokens"] for f in files if f["upload_candidate"]),
            "skill_instructions_plus_knowledge_files": sum(
                f["estimated_tokens"] for f in files
                if f["upload_candidate"] and not f["path"].endswith(("WORKFLOW_PROMPT.md", "OUTPUT_SCHEMA.json"))),
            "workflow_prompt_without_email": next(f["estimated_tokens"] for f in files if f["path"].endswith("WORKFLOW_PROMPT.md")),
        },
        "workspace_studio_limits": "UNVERIFIED — instruction, knowledge-file and prompt size limits, supported runtime "
                                   "formats and structured-output support have not been checked (Phase 4.4).",
        "files": files,
    }
    out["MANIFEST.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="compare a fresh build with files on disk; write nothing")
    args = parser.parse_args()
    built = build(Sources())
    if args.check:
        stale = [name for name, text in built.items()
                 if not (OUT / name).exists() or (OUT / name).read_bytes() != text.encode("utf-8")]
        extra = sorted(p.name for p in OUT.iterdir() if p.is_file() and p.name not in built)
        for name in stale:
            print(f"STALE: workspace-studio/{name}")
        for name in extra:
            print(f"UNEXPECTED FILE: workspace-studio/{name}")
        print("REPRODUCIBLE" if not stale and not extra else "NOT REPRODUCIBLE")
        return 1 if stale or extra else 0
    for name, text in built.items():
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {len(built)} files to workspace-studio/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
