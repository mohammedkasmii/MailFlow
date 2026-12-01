#!/usr/bin/env python3
"""Build the sanitised compact prompt for the Stage 2 EVAL2 accuracy benchmark (owner decision D1).

Usage (repository root):
    python -X utf8 tools/build_eval2_sanitized_prompt.py          # write benchmarks/prompts/eval2_sanitized/*
    python -X utf8 tools/build_eval2_sanitized_prompt.py --check  # rebuild in memory, compare, scan; write nothing

Source: benchmarks/prompts/phase4_5/compact.system.md (unchanged). The real taxonomy definitions and rules are
kept; only the terms whose confidentiality is pending are replaced, by EXACT, counted substitutions:
- the procedure names HIFAD, "HIFAD Express", "Amane Auto Express" and its abbreviation "A.A. Express" become
  "procédure rapide A" / "procédure rapide B";
- three canonical identifiers that embed portal or procedure names are replaced by fictional identifiers
  (ID_MAP below; mapped back to canonical ids locally before validation and scoring);
- one internal knowledge-base rule reference (EDGE-41) is removed from an example explanation.
Portal and organisation names were already anonymised placeholders ([PORTAIL_A], [ASSISTEUR_A], …).
A passing scan does not replace the owner's manual review of the generated prompt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_compat_synthetic as compat  # noqa: E402

OUT = ROOT / "benchmarks" / "prompts" / "eval2_sanitized"
SRC_SYSTEM = "benchmarks/prompts/phase4_5/compact.system.md"
SRC_TEMPLATE = "benchmarks/prompts/phase4_5/user_template.txt"
SRC_LIGHT = "benchmarks/prompts/compat_synthetic/output_schema.light.gemini.json"
# fictional id -> canonical id (local only; never transmitted in this direction)
ID_MAP = {
    "SUB_QUITTANCE_PROC_RAPIDE_SIGNEE": "SUB_QUITTANCE_HIFAD_SIGNEE",
    "SUB_NOTIF_PORTAIL_A": "SUB_OMEGAFLOW",
    "SUB_NOTIF_PORTAIL_B": "SUB_ARDEX_AUTO",
}
# (exact source text, replacement, expected occurrence count) — applied in order
TEXT_REPLACEMENTS = (
    ("(HIFAD, Amane Auto Express, forfait classique)", "(procédure rapide A, procédure rapide B, forfait classique)", 1),
    ("Demande d'offre forfaitaire / HIFAD Express", "Demande d'offre forfaitaire / procédure rapide A", 1),
    ("Retour de quittance HIFAD ou A.A. Express signée", "Retour de quittance signée (procédure rapide A ou B)", 1),
    (" Aucun regroupement (EDGE-41).", " Aucun regroupement.", 1),
)
SENSITIVE_IDS = tuple(ID_MAP.values())
# Residual items kept on purpose and listed for the owner's manual review (not names of organisations/systems).
MANUAL_REVIEW_NOTES = [
    "Anonymised placeholders kept: [PORTAIL_A], [PORTAIL_B], [ASSISTEUR_A], [APPLICATION_PHOTO_A], [AUTH_REDACTED] "
    "(labels of the approved redaction scheme, decision 4 of the Phase 4.3.1 report still open).",
    "Generic sector and technical acronyms kept: PEC, FFT, RC, DC, DTA, EAD, GED, RDV, OTP, SMTP, VIN, Excel.",
    "Canonical taxonomy ids kept unchanged except the three mapped ids; they describe generic business "
    "categories (e.g. CAT_DEVIS, SUB_ARRET_VALEURS).",
    "The six fictional prompt examples (STUDIO-EX-01, -02, -07, -09, -14, -17) are kept; they are already "
    "fictional and EVAL2 was rewritten to avoid overlapping them.",
    "Role wording kept: 'cabinet d'expertise automobile', 'référente messagerie' (no name).",
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read(rel: str) -> str:
    return (ROOT / rel).read_bytes().decode("utf-8")


def sanitize(text: str) -> tuple[str, list[dict]]:
    log = []
    for old, new, expected in TEXT_REPLACEMENTS:
        count = text.count(old)
        if count != expected:
            raise SystemExit(f"Source changed: expected {expected} occurrence(s) of a replacement target, found {count}")
        text = text.replace(old, new)
        log.append({"replaced": "text", "count": count})
    for fictional, canonical in ID_MAP.items():
        pattern = re.compile(rf"(?<![A-Z0-9_]){re.escape(canonical)}(?![A-Z0-9_])")
        count = len(pattern.findall(text))
        if count < 1:
            raise SystemExit("Source changed: a sensitive identifier is no longer present")
        text = pattern.sub(fictional, text)
        log.append({"replaced": "identifier", "fictional": fictional, "count": count})
    return text, log


def scan(texts: dict[str, str]) -> dict[str, list[str]]:
    """Redaction-map terms, pending terms (HIFAD, CID, FMSAR, Amane, OMEGA, ARDEX), the three sensitive canonical
    ids, internal rule references and non-reserved domains. Canonical generic ids are allowed here."""
    pats = [(label, pat) for label, pat in compat.forbidden_terms()
            if not label.startswith(("CANONICAL_ID", "NEUTRALITY", "CANONICAL_SCHEMA_VERSION", "CANONICAL_DETAIL"))]
    pats += [(f"SENSITIVE_ID:{i}", rf"(?<![A-Z0-9_]){re.escape(i)}(?![A-Z0-9_])") for i in SENSITIVE_IDS]
    pats += [("INTERNAL_RULE_REF", r"\bEDGE-\d+"), ("DETAIL_ID", r"\bDET_[A-Z0-9_]+")]
    found = {}
    for name, text in texts.items():
        hits = sorted({label for label, pat in pats if re.search(pat, text)})
        domains = sorted(set(re.findall(r"\b[\w-]+\.(?:fr|com|ma|net|org|io|eu|dz|tn)\b", text)))
        found[name] = hits + [f"DOMAIN:{d}" for d in domains]
    return found


def to_canonical_ids(value):
    """Map fictional ids back to canonical ids in category, subcategory and primary fields (local only)."""
    if not isinstance(value, dict):
        return value
    out = dict(value)
    for key in ("primary_category_id",):
        if isinstance(out.get(key), str):
            out[key] = ID_MAP.get(out[key], out[key])
    for key in ("category_ids", "subcategory_ids"):
        if isinstance(out.get(key), list):
            out[key] = [ID_MAP.get(x, x) if isinstance(x, str) else x for x in out[key]]
    return out


def build() -> dict[str, str]:
    system, log = sanitize(read(SRC_SYSTEM))
    out = {
        "compact_sanitized.system.md": system,
        "output_schema.light.gemini.json": read(SRC_LIGHT),
        "user_template.txt": read(SRC_TEMPLATE),
        "id_mapping.json": json.dumps({"fictional_to_canonical": ID_MAP,
                                       "canonical_to_fictional": {v: k for k, v in ID_MAP.items()}},
                                      ensure_ascii=False, indent=2) + "\n",
    }
    findings = scan({"compact_sanitized.system.md": system, "output_schema.light.gemini.json": out[
        "output_schema.light.gemini.json"], "user_template.txt": out["user_template.txt"]})
    if any(findings.values()):
        raise SystemExit(f"Sanitisation scan failed: {findings}")
    manifest = {
        "purpose": "Stage 2 EVAL2 accuracy benchmark: sanitised compact prompt (owner decision D1). Pending owner "
                   "manual review before any transmission.",
        "generator": "tools/build_eval2_sanitized_prompt.py",
        "sources": {rel: sha((ROOT / rel).read_bytes()) for rel in (SRC_SYSTEM, SRC_TEMPLATE, SRC_LIGHT)},
        "replacements": log,
        "id_mapping": "id_mapping.json (fictional -> canonical, applied to responses before canonical validation)",
        "scan": {"hits": 0, "checked": ["redaction-map terms", "pending terms HIFAD/CID/FMSAR/Amane/OMEGA/ARDEX",
                                         "the three sensitive canonical ids", "internal rule references (EDGE-n)",
                                         "detail ids (DET_)", "non-reserved domains"]},
        "manual_review_notes": MANUAL_REVIEW_NOTES,
        "files": [{"path": f"benchmarks/prompts/eval2_sanitized/{n}", "sha256": sha(t.encode("utf-8"))}
                  for n, t in sorted(out.items())],
    }
    out["MANIFEST.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    built = build()
    if args.check:
        stale = [n for n, t in built.items() if not (OUT / n).exists() or (OUT / n).read_bytes() != t.encode("utf-8")]
        extra = sorted(p.name for p in OUT.iterdir() if p.name not in built) if OUT.exists() else []
        for n in stale:
            print(f"STALE: {n}")
        for n in extra:
            print(f"UNEXPECTED FILE: {n}")
        print("REPRODUCIBLE" if not stale and not extra else "NOT REPRODUCIBLE")
        return 1 if stale or extra else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in built.items():
        (OUT / name).write_bytes(text.encode("utf-8"))
    for name in sorted(built):
        print(f"{name}  {sha(built[name].encode('utf-8'))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
