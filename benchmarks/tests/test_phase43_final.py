"""Phase 4.3 final corrections: regression checks for the Codex closure-review inconsistencies."""
import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import validate_studio_package as validator  # noqa: E402

PKG = ROOT / "workspace-studio"
GUIDE = (ROOT / "docs/PHASE_4_4_STEP1_DISCOVERY_GUIDE.md").read_text(encoding="utf-8")
PLAN = (ROOT / "docs/PHASE_4_4_INTEGRATION_PLAN.md").read_text(encoding="utf-8")


def _examples():
    return {e["example_id"]: e for e in json.loads((PKG / "authoring/examples.json").read_text(encoding="utf-8"))["examples"]}


def _violations(example):
    schema = json.loads((PKG / "OUTPUT_SCHEMA.json").read_text(encoding="utf-8"))
    tax = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
    return validator.contract_violations(example, schema, {s["id"]: c["id"] for c in tax["categories"] for s in c["subcategories"]})


def test_ex17_unknown_action_from_missing_context_requires_review():
    ex17 = _examples()["STUDIO-EX-17"]
    out = ex17["expected_output"]
    assert out["business_action_required"] is None
    assert out["requires_review"] is True and "MISSING_CONTEXT" in out["review_reasons"]
    assert _violations(ex17) == []
    broken = copy.deepcopy(ex17)
    broken["expected_output"].update(requires_review=False, review_reasons=[])
    assert any("unknown action without" in v for v in _violations(broken))


def test_plain_document_transmission_may_keep_unknown_action_without_review():
    ex06 = _examples()["STUDIO-EX-06"]
    assert ex06["expected_output"]["business_action_required"] is None
    assert ex06["expected_output"]["intent_ids"] == ["TRANSMIT_DOCUMENT"] and _violations(ex06) == []


def test_guide_q3_matches_plan_boundary():
    q3 = next(line for line in GUIDE.splitlines() if line.startswith("| Q3"))
    assert "approved Drive knowledge" in q3 and "raw mailbox content" in q3 and "Web only" in q3
    assert "other Workspace content" not in q3
    assert "fichiers de connaissance approuvés" in PLAN and "contenu brut de la boîte aux lettres" in PLAN


def test_guide_documents_web_only_and_unresolved_skills_step():
    assert '**"Web only"**' in GUIDE or '**"Web only" is documented**' in GUIDE
    assert "Ask Gemini with skills" in GUIDE and "does not establish how that exact step behaves" in GUIDE


def test_guide_lists_all_documented_starter_authentication_routes():
    row = next(line for line in GUIDE.splitlines() if line.startswith("| 4 |"))
    assert "refresh token" in row and "Apps Script" in row and "service account" in row


def test_guide_separates_studio_run_limit_from_ai_usage_limit():
    row = next(line for line in GUIDE.splitlines() if line.startswith("| 10 |"))
    assert "resets every 24 hours" in row and "12 AM PT" in row and "not established to be the same counter" in row


def test_plan_example_count_matches_package():
    count = len(_examples())
    stated = re.search(r"On utilise les (\d+) exemples fictifs du paquet", PLAN)
    assert stated and int(stated.group(1)) == count == 17
