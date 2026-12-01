#!/usr/bin/env python3
"""Offline documentation consistency checks added in Phase 4.2 (stdlib only).

Checks: relative links resolve; PRD §0 contract lists every MF requirement defined in the PRD;
ADR-002/ADR-006 and D31/D35 are not 'Accepted'; ADR-001 stays Accepted; the Studio outcome
ledger sums; HEUR_REMINDER_GROUPING is hardened; canonical counts and original rule IDs preserved.
Phase 4.2.1 adds: one KB version across resources, README and PRD; PRD version has a revision note;
summary needs typed (EC-05 requirement, EC-07 feasibility); §0 statuses from the fixed vocabulary;
ADR-008, D23, D28 proposed; security decisions D41/D46 still Pending; grouping needs instance identity.
Does NOT check business correctness.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors = []


def fail(message):
    errors.append(message)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def main():
    docs = list((ROOT / "docs").glob("*.md")) + [ROOT / "README.md"] + list((ROOT / "benchmarks/reports").glob("*/*.md"))
    for md in docs:
        for match in re.finditer(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", md.read_text(encoding="utf-8")):
            target = match.group(1)
            if not target.startswith("http") and not (md.parent / target).exists():
                fail(f"broken link: {md.relative_to(ROOT)} -> {target}")

    prd = read("docs/PRD.md")
    contract = prd.split("## 0. Contrat")[1].split("## 1. Résumé exécutif")[0]
    defined = set(re.findall(r"\| (MF-0\d\d) \|", prd))
    listed = set(re.findall(r"\| (MF-0\d\d) \|", contract))
    if defined != listed:
        fail(f"PRD §0 coverage: missing {sorted(defined - listed)}, extra {sorted(listed - defined)}")

    adr = read("docs/ARCHITECTURE_DECISIONS.md").splitlines()
    log = read("docs/DECISION_LOG.md").splitlines()
    row = lambda lines, key: next(line for line in lines if line.startswith(f"| {key} |"))
    for key in ("ADR-002", "ADR-006"):
        if "Proposed" not in row(adr, key):
            fail(f"{key} must be Proposed")
    if "Accepted" not in row(adr, "ADR-001"):
        fail("ADR-001 must stay Accepted")
    for key in ("D31", "D35"):
        if "Proposed" not in row(log, key).split("|")[5]:
            fail(f"{key} must be Proposed")

    studio = read("benchmarks/reports/workspace-studio-20261130/STUDIO_POC_REPORT.md")
    if "That shows the integration path works" in studio:
        fail("stale Studio claim present")
    ledger = json.loads(read("benchmarks/reports/workspace-studio-20261130/observations.json"))["outcome_ledger"]["w2_summary"]
    if ledger["classified"] + ledger["security_blocked"] + ledger["operational_failures_observed"] != ledger["denominator_messages"]:
        fail("Studio W2 ledger does not sum")

    rules = json.loads(read("knowledge-base/classification_rules.json"))["rules"]
    ids = [r["rule_id"] for r in rules]
    grouping = next(r for r in rules if r["rule_id"] == "HEUR_REMINDER_GROUPING")
    if "default_priority_candidate" in grouping or grouping["enabled"] or grouping["affects_workload_counters"]:
        fail("HEUR_REMINDER_GROUPING not hardened")
    original = [f"RULE_{i:03d}" for i in range(1, 15)] + [
        "DET_OTP", "DET_DSN", "DET_OMEGA_INFO", "DET_REPLY_DSN", "HEUR_JUDICIAL", "HEUR_REFORME", "HEUR_PORTAL_AUTO"]
    missing = [i for i in original if i not in ids]
    if missing:
        fail(f"original rule IDs missing: {missing}")
    taxonomy = json.loads(read("knowledge-base/taxonomy.json"))
    n_cat = len(taxonomy["categories"])
    n_sub = sum(len(c["subcategories"]) for c in taxonomy["categories"])
    if (n_cat, n_sub) != (19, 83):
        fail(f"canonical counts changed: {n_cat}/{n_sub}")

    # --- Phase 4.2.1: version labels -------------------------------------------------------------
    kb_versions = {json.loads(p.read_text(encoding="utf-8"))["metadata"]["schema_version"]
                   for p in (ROOT / "knowledge-base").glob("*.json")}
    if len(kb_versions) != 1:
        fail(f"knowledge-base resources disagree on schema_version: {sorted(kb_versions)}")
    kb_version = sorted(kb_versions)[-1]
    readme = read("README.md")
    readme_version = re.search(r"^\*\*Version (\S+) ·", readme, re.M)
    if not readme_version or readme_version.group(1) != kb_version:
        fail(f"README current version label != KB {kb_version}")
    prd_kb = re.search(r"\*\*Référentiel associé :\*\* MailFlow Knowledge Base `([^`]+)`", prd)
    if not prd_kb or prd_kb.group(1) != kb_version:
        fail(f"PRD 'Référentiel associé' label != KB {kb_version}")
    prd_version = re.search(r"^\*\*Version :\*\* (\S+)", prd, re.M)
    if not prd_version or f"Révision {prd_version.group(1)}" not in prd:
        fail("PRD version has no matching revision note")
    for p in (ROOT / "knowledge-base").glob("*.json"):
        history = json.loads(p.read_text(encoding="utf-8"))["metadata"].get("revision_history", [])
        if not history or history[-1]["version"] != kb_version:
            fail(f"{p.name}: last revision_history entry != schema_version")

    # --- Phase 4.2.1: normative invariants --------------------------------------------------------
    def table_row(text, key):
        return next((line for line in text.splitlines() if line.startswith(f"| {key} |")), "")

    if "Exigence rapportée" not in table_row(contract, "EC-05"):
        fail("PRD EC-05 (email summary) must be an employee-reported requirement")
    if "sous réserve de faisabilité" not in table_row(contract, "EC-07"):
        fail("PRD EC-07 (document summary) must be subject to technical feasibility")
    allowed_status = {"V1", "V1-P", "V1-P (S)", "**V1.1**", "V1.1", "EXCLU", "OUVERT", "V1 (contrainte)"}
    for line in contract.splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 4 and re.fullmatch(r"MF-0\d\d|NF-\d\d(?: à NF-\d\d)?|—", cells[1]):
            if cells[3] not in allowed_status:
                fail(f"PRD §0 {cells[1]}: unknown V1 status {cells[3]!r}")
    if "instance" not in table_row(contract, "MF-033"):
        fail("PRD MF-033 must require request-instance identity")
    adr_status = row(adr, "ADR-008").split("|")[3]
    if not adr_status.strip().startswith("Proposed"):
        fail("ADR-008 (progressive document analysis) must be Proposed")
    for key in ("D23", "D28"):
        if "Proposed" not in row(log, key).split("|")[5]:
            fail(f"{key}: proposed solution/policy must not be Accepted")
    if "faisabilité" not in row(log, "D27").split("|")[5]:
        fail("D27 must distinguish document-summary feasibility")
    # Security decisions are never self-approved: they stay Pending until independent review.
    for key in ("D41", "D46", "D48"):
        status = row(log, key).split("|")[5]
        if "Accepted" in status or "Pending Validation" not in status:
            fail(f"{key}: security decision must stay Pending Validation")
    if "Superseded" not in row(log, "D44").split("|")[5]:
        fail("D44 must be superseded by D46")
    if not grouping.get("request_instance_identity_required"):
        fail("HEUR_REMINDER_GROUPING must require request-instance identity")

    print(f"Docs checked: {len(docs)} | PRD MF ids: {len(defined)} | categories {n_cat} | subcategories {n_sub} "
          f"| rules {len(ids)} | KB {kb_version}")
    for message in errors:
        print("FAIL:", message)
    print("PASS" if not errors else "FAILED")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
