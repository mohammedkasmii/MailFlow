#!/usr/bin/env python3
"""Offline validation of the Workspace Studio knowledge package (Phase 4.3).

Usage (repository root):  python -X utf8 tools/validate_studio_package.py

Checks reproducibility, manifest hashes, canonical coverage, traceability, output-schema shape,
example validity (schema + semantics), isolation from the frozen evaluation set, absence of
confidential data, consistency with the PRD and decision register, statuses and size. Uses only
the standard library plus the repository's own screening patterns. Does NOT check business
correctness, Workspace Studio compatibility or model behaviour.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "benchmarks" / "src")]
import build_studio_package as builder  # noqa: E402
from mailflow_benchmark.output_contract import TYPES as TYPES_SHARED, output_violations, validate  # noqa: E402,F401
from mailflow_benchmark.security_candidate import _credential_spans  # noqa: E402

PKG = ROOT / "workspace-studio"
REQUIRED_SCENARIOS = {
    "devis_requiring_treatment", "devis_informational", "arret_de_valeur", "accord_irrevocable",
    "new_expertise_request", "invoice_transmission", "repeated_reminders", "multiple_requests",
    "amended_devis_same_dossier", "missing_attachments", "acknowledgment", "complaint", "ambiguous_request",
    "prompt_injection", "authentication_only",
}
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, bool(ok), detail))


def kb(name):
    return json.loads((ROOT / "knowledge-base" / name).read_text(encoding="utf-8"))


# --- minimal JSON Schema validator for the subset the generator emits -----------------------------
SUPPORTED = {"$schema", "$id", "title", "description", "type", "properties", "required", "additionalProperties",
             "items", "enum", "const", "minItems", "maxItems", "minLength", "maxLength", "pattern"}
TYPES = TYPES_SHARED  # shared with the Gemini harness (mailflow_benchmark.output_contract)


def keywords(schema, found=None):
    found = set() if found is None else found
    if isinstance(schema, dict):
        found |= set(schema)
        for key in ("items",):
            if key in schema:
                keywords(schema[key], found)
        for sub in schema.get("properties", {}).values():
            keywords(sub, found)
    return found


# --- reusable checks (Phase 4.3.1; imported by benchmarks/tests/test_phase431_studio_package.py) ---
def contract_violations(ex: dict, schema: dict, sub_parent: dict) -> list[str]:
    """Rules for one package example: the shared output contract plus example-only checks."""
    eid = ex["example_id"]
    problems = output_violations(eid, ex["input"], ex["expected_output"], schema, sub_parent)
    if not eid.startswith("STUDIO-EX-"):
        problems.append(f"{eid} identifier")
    return problems


def confidentiality_context() -> dict:
    rmap = builder.load_redaction_map()
    senders = kb("sender_patterns.json")

    def registrable_label(domain):  # label before the public suffix: sender.zohoinvoice.com -> zohoinvoice
        parts = domain.lower().split(".")
        return parts[-3] if len(parts) >= 3 and parts[-2] == "co" else parts[-2]

    observed = [d for o in senders["observed_organizations"] for d in o["observed_domains"]]
    observed += [d for f in senders["sender_families"] for d in f.get("typical_domains", [])]
    labels = {registrable_label(d) for d in observed if "." in d}
    labels -= {"gmail", "yahoo", "hotmail", "outlook", "googlemail"}
    plate = next(x for x in kb("extraction_patterns.json")["patterns"] if x["pattern_id"] == "EXT_PLATE_MA")
    return {"terms": rmap["raw_terms"], "domains": sorted(rmap["domains"]), "labels": sorted(labels),
            "plate": plate["regex"]}


def confidentiality_findings(text: str, ctx: dict) -> list[str]:
    """Content-free findings: raw terms are reported by index or category, never echoed."""
    found = []
    for i, (term, case_sensitive) in enumerate(ctx["terms"]):
        if re.search(rf"(?<![\w-]){re.escape(term)}(?![\w-])", text, 0 if case_sensitive else re.I):
            found.append(f"redaction-map term #{i}")
    if any(re.search(rf"(?<![\w-]){re.escape(d)}(?![\w-])", text, re.I) for d in ctx["domains"]):
        found.append("redaction-map domain")
    if any(re.search(rf"(?<![\w-]){re.escape(lbl)}(?![\w-])", text, re.I) for lbl in ctx["labels"]):
        found.append("label of a KB-observed domain")
    domains = {m.lower() for m in re.findall(r"(?<![\w@./-])((?:[\w-]+\.)+(?:ma|com|fr|net|org|co))(?![\w-])", text)
               if not re.search(r"_instructions\.fr$|_prompt\.fr$", m)} - builder.PUBLIC_DOMAINS - {"json-schema.org"}
    if domains:
        found.append(f"{len(domains)} non-public domain name(s)")
    emails = {m.group(1).lower() for m in re.finditer(r"[\w.+*\-\[\]]+@((?:[\w-]+\.)+[a-z]{2,})", text, re.I)}
    if not emails <= builder.PUBLIC_DOMAINS | {"portail.fictif.exemple.invalid"}:
        found.append("e-mail address outside exemple.invalid / masked public webmail")
    if re.findall(ctx["plate"], text, re.I):
        found.append("vehicle registration (KB plate pattern)")
    if re.findall(r"(?:\+212|\b0)[5-7](?:[ .-]?\d{2}){4}\b", text):
        found.append("phone number")
    if re.findall(r"(?<![\w.-])\d{6,}(?![\w.])", text):
        found.append("run of 6+ digits")

    def secret_like(value):  # prose after "secret :" is not a credential; digits or long mixed case are
        return bool(re.search(r"\d", value) or (len(value) >= 8 and re.search(r"[a-z]", value) and re.search(r"[A-Z]", value)))

    if any(secret_like(text[a:b]) for (a, b), _ in _credential_spans(text)):
        found.append("credential-like value")
    return found


def priority_mentions(on_disk: dict) -> list[str]:
    """Model-facing files must not recommend P1-P4; e-mail inputs quoted in 06 are data and excluded."""
    hits = []
    for name in builder.UPLOAD_CANDIDATES:
        text = on_disk.get(name, "")
        if name == "06_CLASSIFICATION_EXAMPLES.md":
            text = re.sub(r"```text\n.*?```", "", text, flags=re.S)
        if builder.PRIORITY_LEVEL.search(text):
            hits.append(name)
    return hits


def main() -> int:
    built = builder.build(builder.Sources())
    on_disk = {p.name: p.read_bytes().decode("utf-8") for p in PKG.iterdir() if p.is_file()}  # exact bytes
    check("reproducible: regenerated bytes equal files on disk",
          set(built) == set(on_disk) and all(built[k] == on_disk[k] for k in built),
          ", ".join(sorted(k for k in built if built.get(k) != on_disk.get(k))) or "12/12 identical")

    manifest = json.loads(on_disk["MANIFEST.json"])
    stale = [s["path"] for s in manifest["sources"]
             if builder.sha((ROOT / s["path"]).read_bytes()) != s["sha256"]]
    check("manifest: source SHA-256 values match current sources", not stale, ", ".join(stale) or
          f"{len(manifest['sources'])} sources")
    wrong = [f["path"] for f in manifest["files"]
             if builder.sha((ROOT / f["path"]).read_bytes()) != f["sha256"]]
    check("manifest: output SHA-256 values match files", not wrong, ", ".join(wrong) or f"{len(manifest['files'])} files")
    check("manifest: versions match sources", manifest["knowledge_base_version"] == kb("taxonomy.json")["metadata"]["schema_version"]
          and f"**Version :** {manifest['prd_version']}" in (ROOT / "docs/PRD.md").read_text(encoding="utf-8"))

    # --- coverage --------------------------------------------------------------------------------
    tax = kb("taxonomy.json")
    cats = [c["id"] for c in tax["categories"]]
    subs = [s["id"] for c in tax["categories"] for s in c["subcategories"]]
    dims = tax["dimensions"]
    t01, wf = on_disk["01_CLASSIFICATION_TAXONOMY.md"], on_disk["WORKFLOW_PROMPT.md"]
    check("coverage: 19 categories and 83 subcategories in KB", (len(cats), len(subs)) == (19, 83), f"{len(cats)}/{len(subs)}")
    check("coverage: every category and subcategory ID in 01 and in WORKFLOW_PROMPT",
          all(f"`{i}`" in t01 and f"`{i}`" in wf for i in cats + subs))
    schema = json.loads(on_disk["OUTPUT_SCHEMA.json"])
    props = schema["properties"]
    check("coverage: schema enums equal KB vocabularies exactly",
          props["primary_category_id"]["enum"] == cats and props["category_ids"]["items"]["enum"] == cats
          and props["subcategory_ids"]["items"]["enum"] == subs
          and props["intent_ids"]["items"]["enum"] == dims["intent_ids"] and props["flags"]["items"]["enum"] == dims["flags"]
          and props["attachments"]["items"]["properties"]["document_type_candidate"]["enum"] == dims["document_types"])
    id_tokens = set(re.findall(r"\b(?:CAT|SUB)_[A-Z0-9_]+\b", "".join(on_disk.values())))
    check("coverage: no category/subcategory ID outside the canonical taxonomy",
          id_tokens <= set(cats) | set(subs), ", ".join(sorted(id_tokens - set(cats) - set(subs))))

    # --- traceability ----------------------------------------------------------------------------
    for name, text in on_disk.items():
        if name.endswith(".md") and name != "README.md":
            check(f"traceability: {name} has a generated-file header citing hashed sources",
                  "fichier généré par `tools/build_studio_package.py`" in text and bool(re.search(r"\(([0-9a-f]{12})\)", text)))
    rules = kb("classification_rules.json")["rules"]
    for label, ids_, text in (
        ("rules", [r["rule_id"] for r in rules], on_disk["02_BUSINESS_RULES.md"]),
        ("edge cases", [c["case_id"] for c in kb("edge_cases.json")["cases"]], on_disk["02_BUSINESS_RULES.md"]),
        ("glossary terms (owner-pending exclusions aside)",
         [x["term_id"] for x in kb("business_glossary.json")["terms"]
          if x["term_id"] not in builder.load_redaction_map()["excluded_glossary_terms"]], on_disk["04_BUSINESS_GLOSSARY.md"]),
        ("sender families", [x["family_id"] for x in kb("sender_patterns.json")["sender_families"]], on_disk["05_SENDER_PATTERNS.md"]),
    ):
        missing = [i for i in ids_ if f"`{i}`" not in text]
        check(f"traceability: every KB {label} ID present", not missing, ", ".join(missing) or f"{len(ids_)}")
    rule_tokens = set(re.findall(r"\b(?:RULE_\d{3}|DET_[A-Z_]+|HEUR_[A-Z_]+)\b", "".join(on_disk.values())))
    check("traceability: no rule ID outside the KB", rule_tokens <= {r["rule_id"] for r in rules},
          ", ".join(sorted(rule_tokens - {r["rule_id"] for r in rules})))

    # --- schema shape ----------------------------------------------------------------------------
    used = keywords(schema)
    check("schema: only the supported keyword subset is used", used <= SUPPORTED, ", ".join(sorted(used - SUPPORTED)))
    check("schema: top level closed and all properties required",
          schema["additionalProperties"] is False and set(schema["required"]) == set(props))
    flat = json.dumps(schema)
    check("schema: facts-first contract has no priority output", '"priority"' not in flat and "P1" not in json.dumps(props))
    check("schema: document content cannot be claimed as analysed", props["document_content_analyzed"] == {"const": False})

    # --- examples --------------------------------------------------------------------------------
    examples = json.loads((PKG / "authoring/examples.json").read_text(encoding="utf-8"))["examples"]
    sub_parent = {s["id"]: c["id"] for c in tax["categories"] for s in c["subcategories"]}
    problems = [p for ex in examples for p in contract_violations(ex, schema, sub_parent)]
    check("examples: valid against OUTPUT_SCHEMA.json; semantic, cross-field and identifier rules hold", not problems,
          "; ".join(problems[:8]) or f"{len(examples)} examples")
    check("examples: required scenarios all covered", REQUIRED_SCENARIOS <= {e["scenario"] for e in examples},
          ", ".join(sorted(REQUIRED_SCENARIOS - {e["scenario"] for e in examples})))
    check("examples: rendered in 06 exactly as authored",
          all(json.dumps(e["expected_output"], ensure_ascii=False, separators=(",", ":")) in on_disk["06_CLASSIFICATION_EXAMPLES.md"]
              for e in examples))

    # --- frozen-set isolation --------------------------------------------------------------------
    frozen = [c for c in json.loads((ROOT / "benchmarks/data/synthetic_emails.json").read_text(encoding="utf-8"))["cases"]
              if c["split"] == "test"]

    def shingles(text, n=6):
        words = re.findall(r"\w+", text.casefold())
        return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}

    frozen_sh = set().union(*(shingles(c["email"]["subject"] + " " + c["email"]["body"] + " " + c["email"]["quoted_history"])
                              for c in frozen))
    example_sh = set().union(*(shingles(" ".join([e["input"]["subject"], e["input"]["current_body"], e["input"]["quoted_history"]]))
                               for e in examples))
    check("frozen set: no 6-word overlap between examples and TEST-001…031", not (frozen_sh & example_sh),
          f"{len(frozen)} frozen cases; overlaps {len(frozen_sh & example_sh)}")
    check("frozen set: no TEST- identifiers in the package", not re.search(r"\bTEST-\d{3}\b", "".join(on_disk.values())))

    # --- confidentiality: EVERY generated file, including MANIFEST.json and non-upload files -------
    ctx = confidentiality_context()
    for name in sorted(on_disk):
        found = confidentiality_findings(on_disk[name], ctx)
        check(f"confidential: {name}", not found, "; ".join(found))
    check("confidential: manifest carries no raw denylist", "organisation_terms" not in on_disk["MANIFEST.json"])

    # --- facts first ------------------------------------------------------------------------------
    hits = priority_mentions(on_disk)
    check("facts-first: no P1-P4 guidance in model-facing files (e-mail inputs in 06 excluded)", not hits, ", ".join(hits))
    backend = on_disk.get("BACKEND_PRIORITY_POLICY_PROPOSED.md", "")
    check("facts-first: backend priority policy kept apart, not an upload candidate",
          "Ne pas téléverser" in backend and "BACKEND_PRIORITY_POLICY_PROPOSED.md" not in builder.UPLOAD_CANDIDATES)
    edge30 = next(line for line in on_disk["02_BUSINESS_RULES.md"].splitlines() if line.startswith("| `EDGE-30`"))
    check("grouping: EDGE-30 requires a validated request-instance identity", "identité de l'instance" in edge30)

    # --- consistency with PRD and decision register -----------------------------------------------
    prd = (ROOT / "docs/PRD.md").read_text(encoding="utf-8")
    ec_prd = [line for line in prd.split("### 0.1")[1].split("### 0.2")[0].splitlines() if line.startswith("| EC-")]
    readme = on_disk["README.md"]
    check("PRD: README reproduces PRD §0.1 EC-01…EC-10 verbatim", len(ec_prd) == 10 and all(r in readme for r in ec_prd))
    ec = {r.split("|")[1].strip(): r for r in ec_prd}
    check("PRD: EC-05 email summary is a reported requirement; EC-07 document summary subject to feasibility",
          "Exigence rapportée" in ec["EC-05"] and "sous réserve de faisabilité" in ec["EC-07"])
    skill = on_disk["SKILL_INSTRUCTIONS.md"]
    check("PRD: skill requires a short factual French summary and never claims document analysis",
          "résumé court et factuel en français" in skill and "`document_content_analyzed` vaut toujours `false`" in skill)
    adr = (ROOT / "docs/ARCHITECTURE_DECISIONS.md").read_text(encoding="utf-8")
    adr_rows = [line for line in adr.splitlines() if re.match(r"\| ADR-00[1-9] \|", line)]
    check("decisions: README reproduces the current ADR table rows", all(r in readme for r in adr_rows))
    adr_status = {r.split("|")[1].strip(): r.split("|")[3] for r in adr_rows}
    check("decisions: Studio (ADR-003) and facts-first (ADR-006) remain Proposed",
          "Proposed" in adr_status["ADR-003"] and "Proposed" in adr_status["ADR-006"])
    check("decisions: package presents facts-first as proposed, not validated",
          "PROPOSED_DESIGN_PRINCIPLE" in on_disk["03_PRIORITY_SIGNALS.md"] and "non validé" in schema["description"]
          and "proposé, non démontré" in on_disk["03_PRIORITY_SIGNALS.md"])

    # --- statuses --------------------------------------------------------------------------------
    blocks = t01.split("\n### `CAT_")[1:]
    check("statuses: every category block shows its validation status",
          len(blocks) == 19 and all("Statut : PENDING_HUMAN_VALIDATION" in b for b in blocks))
    grouping = on_disk["02_BUSINESS_RULES.md"].split("### `HEUR_REMINDER_GROUPING`")[1].split("\n### ")[0]
    check("statuses: reminder grouping shown as disabled", "**désactivée**" in grouping)
    check("statuses: employee focus views keep importance and mapping provenance",
          t01.count("(EMPLOYEE_CONFIRMED) — n'est pas une urgence") == 3 and t01.count("PROPOSED, PENDING_VALIDATION") == 3)

    # --- report ----------------------------------------------------------------------------------
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
    est = manifest["token_estimation"]
    print("\nSize (heuristic token estimate: " + est["method"] + ")")
    for f in manifest["files"]:
        print(f"  {f['path']:<52} {f['bytes']:>7} bytes  ~{f['estimated_tokens']:>6} tokens"
              + ("  upload candidate" if f["upload_candidate"] else ""))
    print(f"  upload candidates total ~{est['upload_candidates_total']} tokens; skill + knowledge files "
          f"~{est['skill_instructions_plus_knowledge_files']}; workflow prompt ~{est['workflow_prompt_without_email']} "
          "(before the e-mail is inserted)")
    print("  Workspace Studio limits: " + manifest["workspace_studio_limits"])
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed — {'PASS' if not failed else 'FAILED'}")
    print("NOT validated: business correctness, Studio compatibility, model behaviour, real e-mail patterns.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
