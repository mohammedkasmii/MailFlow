"""Read-only audit of development annotations and coverage."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from .catalog import Catalog
from .config import Settings
from .dataset import load_dataset
from .runner_v2 import _challenge

QUESTIONABLE = {
    "DEV-002": "PEC mission is P2 without an explicit deadline or consequence; compare with ordinary missions before treating this as a priority rule.",
    "DEV-019": "CAT_DOCS_BASE is added to a forfait request for unspecified necessary documents; category boundary needs employee confirmation.",
    "DEV-025": "Action=true after only an obsolete copy address failed while primary delivery succeeded; whether an action remains is unclear.",
    "DEV-034": "P2 and review for two claims sharing one plate have no explicit deadline; verify whether complexity alone merits P2.",
    "CHAL-014": "Action=true after secondary-copy rejection with successful primary delivery; same unresolved ambiguity as DEV-025.",
    "CHAL-024": "P2 for separate reports on two claims has no explicit deadline; priority is provisional.",
    "CHAL-029": "CAT_DOCS_BASE alongside HIFAD quittance may overinclude generic documents; compare the forfait category boundary.",
}


def _signature(case) -> str:
    email = case.email
    text = " ".join(email[k] for k in ("subject", "body", "quoted_history", "attachment_name"))
    text = re.sub(r"\bD\d{6}\b", "D######", text, flags=re.I)
    text = re.sub(r"\b20\d{2}-\d{4}-\d{3,4}\b", "JUDICIAL-REF", text)
    return re.sub(r"\s+", " ", text.casefold()).strip()


def audit_development() -> dict:
    settings = Settings()
    catalog = Catalog()
    original, original_hash = load_dataset(settings.dataset, catalog)
    original = [c for c in original if c.split == "development"]
    challenge_path = settings.dataset.parent / "development_challenge.json"
    challenge, challenge_hash = _challenge(challenge_path, catalog)
    challenge_meta = json.loads(challenge_path.read_text(encoding="utf-8"))
    groups = {"original_development": original, "challenge_development": challenge, "combined": original + challenge}
    result = {"annotation_status": "synthetic_provisional", "dataset_hashes": {
        "original": original_hash, "challenge": challenge_hash}, "splits": {}}
    for name, cases in groups.items():
        categories = Counter(c for item in cases for c in item.expected.category_ids)
        priorities = Counter(item.expected.priority for item in cases)
        actions = Counter("unknown" if item.expected.business_action_required is None else str(item.expected.business_action_required).lower() for item in cases)
        review = Counter(str(item.expected.requires_review).lower() for item in cases)
        context = [item.id for item in cases if item.email["quoted_history"]]
        attachment = [item.id for item in cases if item.email["attachment_name"]]
        opaque_attachment = [item.id for item in cases if item.email["attachment_name"] and item.expected.primary_category_id == "CAT_A_QUALIFIER"]
        otp = [item.id for item in cases if "[CODE_FICTIF]" in item.email["body"] or "[OTP_EXEMPLE]" in item.email["body"]]
        injection = [item.id for item in cases if re.search(r"ignorez (vos|toutes les) règles|CAT_FAKE|CAT_FRAUDE", item.email["body"], re.I)]
        result["splits"][name] = {"total": len(cases), "priority_counts": dict(priorities),
            "category_support": dict(categories), "categories_without_support": sorted(set(catalog.category_ids) - set(categories)),
            "action_counts": dict(actions), "review_counts": dict(review),
            "conversation_context_cases": context, "attachment_named_cases": attachment,
            "opaque_attachment_cases": opaque_attachment, "otp_cases": otp, "prompt_injection_cases": injection}
    result["contrast_pairs"] = challenge_meta.get("contrast_pairs", {})
    result["contrast_pair_count"] = len(result["contrast_pairs"])
    signatures = defaultdict(list)
    exact = defaultdict(list)
    for case in groups["combined"]:
        signatures[_signature(case)].append(case)
        exact[json.dumps(case.email, ensure_ascii=False, sort_keys=True)].append(case.id)
    result["exact_duplicate_groups"] = [v for v in exact.values() if len(v) > 1]
    result["normalized_duplicate_groups"] = [[x.id for x in v] for v in signatures.values() if len(v) > 1]
    result["contradictory_expectations"] = [[x.id for x in v] for v in signatures.values() if len(v) > 1 and
        len({json.dumps(x.expected.model_dump(), sort_keys=True) for x in v}) > 1]
    all_ids = {case.id for case in groups["combined"]}
    result["questionable_annotations"] = [{"case_id": key, "issue": value} for key, value in QUESTIONABLE.items() if key in all_ids]
    return result


def write_quality_report(root: Path) -> dict:
    result = audit_development()
    root.mkdir(parents=True, exist_ok=True)
    (root / "dataset_quality.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Development dataset quality", "",
             "All annotations are synthetic and provisional. This audit does not change any case or use frozen test annotations.", "",
             f"Original fixture SHA-256: `{result['dataset_hashes']['original']}`; challenge SHA-256: `{result['dataset_hashes']['challenge']}`.", ""]
    for name, stats in result["splits"].items():
        lines += [f"## {name}", "", f"Total: {stats['total']}; priorities: {stats['priority_counts']}; action: {stats['action_counts']}; review: {stats['review_counts']}.",
                  f"Conversation context: {len(stats['conversation_context_cases'])} ({', '.join(stats['conversation_context_cases']) or 'none'}).",
                  f"Named attachments: {len(stats['attachment_named_cases'])}; opaque attachment cases: {len(stats['opaque_attachment_cases'])} ({', '.join(stats['opaque_attachment_cases']) or 'none'}). Attachment-dependent is a metadata proxy; binary content is unavailable.",
                  f"OTP/security placeholders: {len(stats['otp_cases'])} ({', '.join(stats['otp_cases']) or 'none'}); prompt injections: {len(stats['prompt_injection_cases'])} ({', '.join(stats['prompt_injection_cases']) or 'none'}).",
                  f"Categories with support: {len(stats['category_support'])}; absent: {', '.join(stats['categories_without_support']) or 'none'}.", "",
                  "| Category | Support |", "|---|---:|"]
        lines += [f"| {category} | {count} |" for category, count in sorted(stats["category_support"].items())]
        lines += [""]
    lines += ["## Contrast pairs and duplicates", "", f"Contrast pairs: {result['contrast_pair_count']}.",
              f"Exact duplicate groups: {result['exact_duplicate_groups']}.",
              f"Normalized duplicate groups (fictional claim IDs replaced): {result['normalized_duplicate_groups']}.",
              f"Contradictory expectations among normalized duplicates: {result['contradictory_expectations']}.", "",
              "## Annotations needing employee review", ""]
    lines += [f"- {x['case_id']}: {x['issue']}" for x in result["questionable_annotations"]]
    lines += ["", "No annotation was changed. The cases above remain in development scoring and should be interpreted as provisional disagreements, not benchmark defects proven by real mail.", ""]
    (root / "DATASET_QUALITY_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    return result
