"""Phase 4.3 closure regression tests (offline, fictional data; no confidential term is written here)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build_studio_package as builder  # noqa: E402
import validate_studio_package as validator  # noqa: E402

PKG = ROOT / "workspace-studio"


def _examples():
    return {e["example_id"]: e for e in json.loads((PKG / "authoring/examples.json").read_text(encoding="utf-8"))["examples"]}


def _violations(example):
    schema = json.loads((PKG / "OUTPUT_SCHEMA.json").read_text(encoding="utf-8"))
    tax = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
    return validator.contract_violations(example, schema, {s["id"]: c["id"] for c in tax["categories"] for s in c["subcategories"]})


def test_internal_application_glossary_entry_omitted_and_names_not_merged():
    glossary = (PKG / "04_BUSINESS_GLOSSARY.md").read_text(encoding="utf-8")
    assert "(`GLOS_027`)" not in glossary
    assert "GLOS_027" in builder.load_redaction_map()["excluded_glossary_terms"]
    raw = json.loads((ROOT / "tools/confidential/studio_redaction_map.json").read_text(encoding="utf-8"))
    app_groups = [g for g in raw["named_systems"] if g["label"].startswith("APPLICATION_METIER_INTERNE")]
    assert len(app_groups) == 2 and all(len(g["terms"]) == 1 for g in app_groups)  # one label per name


def test_automatic_origin_never_implies_no_action():
    skill = (PKG / "SKILL_INSTRUCTIONS.md").read_text(encoding="utf-8")
    false_rule = next(line for line in skill.splitlines() if line.startswith("- `false`"))
    assert "**seulement**" in false_rule and "purement informatif" in false_rule
    assert "Le caractère **automatique** d'un message ne prouve jamais qu'aucune action n'est requise" in skill
    ex = _examples()
    assert ex["STUDIO-EX-16"]["expected_output"]["business_action_required"] is True
    assert ex["STUDIO-EX-17"]["expected_output"]["business_action_required"] is None
    assert _violations(ex["STUDIO-EX-16"]) == [] and _violations(ex["STUDIO-EX-17"]) == []


def test_unreadable_document_rule_is_fact_only():
    skill = (PKG / "SKILL_INSTRUCTIONS.md").read_text(encoding="utf-8")
    rule = next(line for line in skill.splitlines() if line.startswith("- Document illisible"))
    assert "DOC_INCONNU" in rule and "ATTACHMENT_CONTENT_NEEDED" in rule and "N'invente aucun contenu" in rule
    assert not builder.PRIORITY_LEVEL.search(rule)


def test_phase44_plan_boundary_criteria():
    plan = (ROOT / "docs/PHASE_4_4_INTEGRATION_PLAN.md").read_text(encoding="utf-8")
    for phrase in ("contenu brut de la boîte aux lettres", "fichiers de connaissance approuvés", "chaque cas transmis",
                   "chaque cas retenu", "authentification d'un déclencheur entrant", "Non concluant"):
        assert phrase in plan, phrase
    assert "5/5" not in plan


def test_manifest_counts_sources_correctly():
    manifest = json.loads((PKG / "MANIFEST.json").read_text(encoding="utf-8"))
    assert len(manifest["sources"]) == 17
