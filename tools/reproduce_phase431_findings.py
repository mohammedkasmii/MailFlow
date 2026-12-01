#!/usr/bin/env python3
"""Probe the six Codex Phase 4.3 findings on any copy of the repository (offline, content-free).

Usage:  python -X utf8 tools/reproduce_phase431_findings.py [--root PATH]

--root defaults to this repository; point it at an extracted safety snapshot for the "before"
state. The confidential terms come from THIS repository's internal redaction map and are never
printed: findings are counts and booleans only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tools"))
import build_studio_package as builder  # noqa: E402

PRIORITY = re.compile(r"\bP[1-4]\b")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(HERE))
    root = Path(parser.parse_args().root)
    pkg = root / "workspace-studio"
    terms = builder.load_redaction_map()["raw_terms"]

    def term_hits(text):
        return sum(bool(re.search(rf"(?<![\w-]){re.escape(t)}(?![\w-])", text, 0 if cs else re.I)) for t, cs in terms)

    report: dict = {"root": "repository" if root == HERE else "other copy"}
    manifest = (pkg / "MANIFEST.json").read_text(encoding="utf-8")
    validator_src = (root / "tools/validate_studio_package.py").read_text(encoding="utf-8")
    report["F1_manifest_confidentiality"] = {
        "redaction_map_terms_found_in_manifest": term_hits(manifest),
        "manifest_has_raw_denylist_key": "organisation_terms" in manifest,
        "validator_excludes_manifest_from_scan": 'if k != "MANIFEST.json"' in validator_src,
        "generated_files_with_any_term": sorted(p.name for p in pkg.iterdir() if p.is_file()
                                                and term_hits(p.read_bytes().decode("utf-8"))),
    }
    cases = {c["case_id"]: c for c in json.loads((root / "knowledge-base/edge_cases.json").read_text(encoding="utf-8"))["cases"]}
    edge30 = cases["EDGE-30"]["expected_behavior"]
    report["F2_edge30"] = {"requires_request_instance_identity": "instance" in edge30,
                           "relies_on_same_reference_and_type": "même référence de dossier et même type de demande)" in edge30}
    examples = {e["example_id"]: e["expected_output"]
                for e in json.loads((pkg / "authoring/examples.json").read_text(encoding="utf-8"))["examples"]}
    report["F3_document_analysis_review"] = {
        ex_id: {"document_analysis_needed": examples[ex_id]["document_analysis_needed"]["value"],
                "requires_review": examples[ex_id]["requires_review"],
                "contradiction": examples[ex_id]["document_analysis_needed"]["value"] is True
                and not examples[ex_id]["requires_review"]}
        for ex_id in ("STUDIO-EX-01", "STUDIO-EX-09")}
    ex9 = examples["STUDIO-EX-09"]
    report["F4_request_identifiers"] = {
        "single_mixed_list": "request_instance_ids" in ex9.get("reminder_signals", {}),
        "mixed_list_size": len(ex9.get("reminder_signals", {}).get("request_instance_ids", [])),
        "separated_current_superseded_historical": set(ex9.get("request_identifiers", {})) ==
        {"current", "superseded", "related_historical"},
    }
    upload = ("SKILL_INSTRUCTIONS.md", "01_CLASSIFICATION_TAXONOMY.md", "02_BUSINESS_RULES.md", "03_PRIORITY_SIGNALS.md",
              "04_BUSINESS_GLOSSARY.md", "05_SENDER_PATTERNS.md", "06_CLASSIFICATION_EXAMPLES.md",
              "07_SECURITY_INSTRUCTIONS.md", "WORKFLOW_PROMPT.md", "OUTPUT_SCHEMA.json")
    counts = {}
    for name in upload:
        text = (pkg / name).read_text(encoding="utf-8")
        if name.startswith("06_"):
            text = re.sub(r"```text\n.*?```", "", text, flags=re.S)
        counts[name] = len(PRIORITY.findall(text))
    report["F5_priority_levels_in_model_facing_files"] = {"total": sum(counts.values()),
                                                          "per_file": {k: v for k, v in counts.items() if v}}
    plan = (root / "docs/PHASE_4_4_INTEGRATION_PLAN.md").read_text(encoding="utf-8")
    e1 = next((line for line in plan.splitlines() if line.startswith("| **E1**")), "")
    e2 = next((line for line in plan.splitlines() if line.startswith("| **E2**")), "")
    report["F6_phase44_plan"] = {
        "e1_depends_on_e2_and_e2_on_e1": "(E2)" in e1 and e2.rstrip(" |").split("|")[-1].strip().startswith("E1"),
        "defines_observation_of_model_bound_input": "effectivement transmis" in plan,
        "defines_inconclusive_outcome": "Non concluant" in plan,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
