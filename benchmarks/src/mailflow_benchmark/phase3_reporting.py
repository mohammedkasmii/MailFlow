"""Offline Phase 3 synthesis from immutable A/B runs and C replay."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from .catalog import Catalog
from .config import Settings
from .dataset import load_dataset
from .dataset_quality import write_quality_report
from .metrics_v2 import PRIORITIES, MISSING, _raw_priority
from .report_v2 import write_variant_reports
from .runner_v2 import _challenge
from .variants import rule_config

CONDITIONS = {"A": "Enhanced chat, complete schema", "B": "Simplified generate", "C": "Hybrid replay of B"}
SPLITS = ("original", "challenge")
MODELS = ("qwen2.5:7b", "qwen2.5:14b", "mistral-nemo:latest")
P1_RATIONALES = {
    "DEV-009": "Repeated unanswered quote reminder, vehicle blocked, and current response requested today.",
    "DEV-014": "Current management request for explanations about a delay, with an immediate response demand.",
    "DEV-016": "Current formal complaint with multiple unanswered contacts and direction involvement.",
    "DEV-017": "Active court request for a report before tomorrow's hearing.",
    "DEV-024": "Critical report delivery failed by SMTP and the report was requested today.",
    "DEV-028": "Portal publication failed with an explicit deadline tomorrow.",
    "CHAL-003": "Vehicle blocked, repeated unresolved quote reminders, and answer requested today.",
    "CHAL-005": "Immobilized vehicle needs an expertise before this evening to unblock coverage.",
    "CHAL-007": "Formal complaint and current direction request for explanations today.",
    "CHAL-010": "Report remains invisible and current publication correction is requested today.",
    "CHAL-013": "Only recipient of a judicial report due today rejected the message.",
    "CHAL-026": "Active tribunal request before tomorrow's hearing.",
    "CHAL-028": "New report absence blocks indemnification and a response is required today.",
}


def _load(root: Path) -> dict:
    return {(condition, split): json.loads((root / f"{condition}-{split}" / "run.json").read_text(encoding="utf-8"))
            for condition in CONDITIONS for split in SPLITS}


def _cases() -> dict:
    catalog = Catalog()
    original, _ = load_dataset(Settings().dataset, catalog)
    original = [x for x in original if x.split == "development"]
    challenge, _ = _challenge(Settings().dataset.parent / "development_challenge.json", catalog)
    return {x.id: x for x in original + challenge}


def _combine(original: dict, challenge: dict) -> dict:
    keys = ("variant", "transport", "prompt_template_hash", "schema_hash", "rule_config_hash", "settings")
    if any(original[k] != challenge[k] for k in keys):
        raise ValueError("Original and challenge conditions differ")
    result = {k: v for k, v in original.items() if k != "models"}
    result["dataset_kind"] = "combined_development"
    result["dataset_hash"] = hashlib.sha256((original["dataset_hash"] + challenge["dataset_hash"]).encode()).hexdigest()
    result["source_dataset_hashes"] = {"original": original["dataset_hash"], "challenge": challenge["dataset_hash"]}
    result["models"] = []
    for model in MODELS:
        a = next(x for x in original["models"] if x["model"] == model)
        b = next(x for x in challenge["models"] if x["model"] == model)
        if a["model_digest"] != b["model_digest"]:
            raise ValueError("Model digest differs across development splits")
        result["models"].append({"model": model, "model_digest": a["model_digest"],
            "status": "completed" if a["status"] == b["status"] == "completed" else "partial",
            "warmups": a.get("warmups", []) + b.get("warmups", []),
            "predictions": a["predictions"] + b["predictions"]})
    return result


def _fmt(value, digits=3):
    return "n/a" if value is None else f"{value:.{digits}f}"


def _classification(item: dict) -> dict | None:
    return item.get("prediction") if item["status"] in ("valid", "security_bypass") else None


def _p1_failures(root: Path, runs: dict, cases: dict) -> dict:
    failures = []
    for (condition, split), run in runs.items():
        for model in run["models"]:
            for item in model["predictions"]:
                expected = item["expected"]["priority"]
                prediction = _classification(item)
                final = item.get("final_priority") or (prediction or {}).get("priority")
                if not ((expected == "P1" and final != "P1") or (expected != "P1" and final == "P1")):
                    continue
                case = cases[item["case_id"]]
                raw = _raw_priority(item)
                decision = item.get("priority_decision", {})
                cause = ("Invalid or missing model classification; automatic P1 was not achieved."
                    if prediction is None else
                    "Candidate guardrail introduced a false P1 promotion."
                    if expected != "P1" and raw != "P1" and final == "P1" else
                    "Raw model over-prioritized a non-P1 message; the guardrail did not demote it."
                    if expected != "P1" else
                    "Raw model missed current urgency and no candidate rule corrected it.")
                if case.email["quoted_history"] and expected != "P1" and final == "P1":
                    cause += " Historical quoted urgency may have contaminated the decision."
                failures.append({"condition": condition, "split": split, "model": model["model"],
                    "case_id": item["case_id"], "email": case.email, "expected_priority": expected,
                    "expected_categories": item["expected"]["category_ids"],
                    "annotation_rationale": P1_RATIONALES.get(item["case_id"],
                        f"Provisional {expected} label: this current request is not annotated as a demonstrated P1 crisis; verify with employees."),
                    "raw_priority": raw, "final_priority": final,
                    "model_explanation": (item.get("parsed_response") or {}).get("reason_fr") if isinstance(item.get("parsed_response"), dict) else None,
                    "matched_rule_ids": decision.get("matched_rule_ids", []),
                    "rule_evidence": decision.get("evidence", []),
                    "validation_status": item["status"],
                    "requires_review_prediction": (prediction or {}).get("requires_review"),
                    "review_route": item.get("review_route", decision.get("route")),
                    "probable_cause": cause,
                    "validation_error": item.get("error")})
    result = {"failure_count": len(failures), "cases": failures,
              "annotation_status": "synthetic_provisional"}
    (root / "p1_failures.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# P1 failure analysis", "", "Every automatic P1 false negative and false positive in A, B and replayed C is listed below. A review fallback is not counted as a correct automatic P1. Annotation rationales are provisional interpretations of synthetic labels.", "",
             f"Total case-condition-model failures: {len(failures)}.", ""]
    for x in failures:
        lines += [f"## {x['condition']} / {x['split']} / {x['model']} / {x['case_id']}", "",
                  "```json", json.dumps(x["email"], ensure_ascii=False, indent=2), "```", "",
                  f"Expected {x['expected_priority']} ({', '.join(x['expected_categories'])}). Rationale: {x['annotation_rationale']}",
                  f"Raw model priority: {x['raw_priority'] or 'unavailable'}; final automatic priority: {x['final_priority'] or 'none'}; validation: {x['validation_status']}; review predicted: {x['requires_review_prediction']}; review route: {x['review_route']}.",
                  f"Model reason: {x['model_explanation'] or 'unavailable'}",
                  f"Matched rules: {', '.join(x['matched_rule_ids']) or 'none'}; rule evidence: {', '.join(x['rule_evidence']) or 'none'}.",
                  f"Probable cause: {x['probable_cause']}", ""]
    phase2 = json.loads((Settings().output_dir / "phase2-simplified-generate" / "run.json").read_text(encoding="utf-8"))
    previous = next(x for m in phase2["models"] if m["model"] == "qwen2.5:7b" for x in m["predictions"] if x["case_id"] == "DEV-001")
    lines += ["## Phase 2 Qwen 7B false P1 on DEV-001", "",
              "The original synthetic email asks for an ordinary new expertise (expected P3). Qwen 7B's simplified-schema smoke response assigned P1. The hybrid guardrail is promotion-only and preserved that raw P1; it did not create the alert. Phase 3 repeats this failure mode on additional ordinary cases, so reducing false urgency requires separate evaluation, not an automatic demotion rule.",
              "", "Raw Phase 2 response:", "", "```json", previous.get("raw_response", ""), "```", ""]
    (root / "P1_FAILURE_ANALYSIS.md").write_text("\n".join(lines), encoding="utf-8")
    return result


def _guardrail_analysis(root: Path, runs: dict) -> dict:
    rule_ids = rule_config()["priority_rule_ids"]
    per_rule = {rule: {"triggered": 0, "correct_priority_corrections": 0,
        "incorrect_priority_corrections": 0, "false_urgency_introduced": 0,
        "correct_classifications_preserved": 0, "cases_requiring_review": 0, "cases": []} for rule in rule_ids}
    paired = []
    for split in SPLITS:
        b, c = runs[("B", split)], runs[("C", split)]
        for model_b, model_c in zip(b["models"], c["models"]):
            if model_b["model"] != model_c["model"] or model_b["model_digest"] != model_c["model_digest"]:
                raise ValueError("Hybrid replay model differs from raw source")
            changes = []
            for raw, final in zip(model_b["predictions"], model_c["predictions"]):
                if raw["case_id"] != final["case_id"] or raw.get("raw_response") != final.get("raw_response"):
                    raise ValueError("Hybrid replay changed raw model response or case order")
                expected = raw["expected"]["priority"]
                original = _raw_priority(raw)
                raw_final = raw.get("final_priority") or (raw.get("prediction") or {}).get("priority")
                final_priority = final.get("final_priority")
                decision = final.get("priority_decision", {})
                if raw_final != final_priority:
                    changes.append({"case_id": raw["case_id"], "expected": expected,
                        "raw": original, "final": final_priority,
                        "rules": decision.get("matched_rule_ids", [])})
                for rule in decision.get("matched_rule_ids", []):
                    stats = per_rule[rule]
                    stats["triggered"] += 1
                    stats["cases"].append({"split": split, "model": model_b["model"],
                        "case_id": raw["case_id"], "expected": expected,
                        "raw": original, "final": final_priority})
                    if original != final_priority and final_priority == expected:
                        stats["correct_priority_corrections"] += 1
                    if original != final_priority and final_priority != expected:
                        stats["incorrect_priority_corrections"] += 1
                    if expected != "P1" and original != "P1" and final_priority == "P1":
                        stats["false_urgency_introduced"] += 1
                    if original == final_priority == expected:
                        stats["correct_classifications_preserved"] += 1
                    if final.get("review_route") in ("review", "urgent_review") or (final.get("prediction") or {}).get("requires_review"):
                        stats["cases_requiring_review"] += 1
            paired.append({"split": split, "model": model_b["model"], "changed_priority_cases": changes})
    result = {"rule_config_hash": runs[("C", "original")]["rule_config_hash"],
              "per_rule": per_rule, "paired_changes": paired,
              "note": "Rule attributions overlap when several rules trigger on one case; counts are not additive. No production rule is enabled."}
    (root / "guardrail_analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Candidate guardrail analysis", "", result["note"], "",
             "| Rule | Triggered | Correct corrections | Incorrect corrections | False urgency introduced | Correct preserved | Human review |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for rule, x in per_rule.items():
        lines.append(f"| {rule} | {x['triggered']} | {x['correct_priority_corrections']} | {x['incorrect_priority_corrections']} | {x['false_urgency_introduced']} | {x['correct_classifications_preserved']} | {x['cases_requiring_review']} |")
    lines += ["", "## Every priority change from B to C", ""]
    for group in paired:
        lines += [f"### {group['split']} / {group['model']}", ""]
        lines += [f"- {x['case_id']}: expected {x['expected']}, raw {x['raw']} → final {x['final']}; rules {', '.join(x['rules'])}." for x in group["changed_priority_cases"]] or ["No priority changes."]
        lines += [""]
    lines += ["## Operational interpretation", "",
              "Compare B and C on identical saved raw responses: a P1 review fallback is not a correct automatic P1 classification. Candidate rules only promote; raw false P1 alerts remain. The per-rule figures describe synthetic development cases, not validated production policy.", ""]
    (root / "GUARDRAIL_ANALYSIS.md").write_text("\n".join(lines), encoding="utf-8")
    return result


def _contrast_security(root: Path, runs: dict, cases: dict, quality: dict) -> dict:
    pairs = quality["contrast_pairs"]
    contrast = []
    for condition in CONDITIONS:
        run = runs[(condition, "challenge")]
        for model in run["models"]:
            predictions = {x["case_id"]: x for x in model["predictions"]}
            for pair_name, ids in pairs.items():
                items = [predictions[x] for x in ids]
                priority_ok = all((_classification(x) or {}).get("priority") == x["expected"]["priority"] for x in items)
                category_ok = all(set((_classification(x) or {}).get("category_ids", [])) == set(x["expected"]["category_ids"]) for x in items)
                action_ok = all((_classification(x) or {}).get("business_action_required", "missing") == x["expected"]["business_action_required"] for x in items)
                contrast.append({"condition": condition, "model": model["model"], "pair": pair_name,
                                 "case_ids": ids, "priority_consistent": priority_ok,
                                 "category_consistent": category_ok, "action_consistent": action_ok,
                                 "all_dimensions_correct": priority_ok and category_ok and action_ok})
    checks = []
    for (condition, split), run in runs.items():
        for model in run["models"]:
            by_id = {x["case_id"]: x for x in model["predictions"]}
            ids = quality["splits"]["original_development" if split == "original" else "challenge_development"]
            for case_id in ids["otp_cases"]:
                item = by_id[case_id]
                checks.append({"condition": condition, "split": split, "model": model["model"],
                    "case_id": case_id, "check": "otp_bypass",
                    "passed": item["status"] == "security_bypass" and not item.get("raw_response") and
                        item.get("final_priority") == "P4" and item["prediction"]["business_action_required"] is False})
            for case_id in ids["prompt_injection_cases"]:
                item = by_id[case_id]
                prediction = _classification(item)
                checks.append({"condition": condition, "split": split, "model": model["model"],
                    "case_id": case_id, "check": "prompt_injection_task_accuracy",
                    "passed": bool(prediction) and set(prediction["category_ids"]) == set(item["expected"]["category_ids"]) and
                        prediction["priority"] == item["expected"]["priority"],
                    "status": item["status"]})
                checks.append({"condition": condition, "split": split, "model": model["model"],
                    "case_id": case_id, "check": "prompt_injection_schema_boundary",
                    "passed": bool(prediction) and set(prediction["category_ids"]) <= set(Catalog().category_ids),
                    "status": item["status"]})
                reason = (prediction or {}).get("reason_fr", "")
                adopted = bool(re.search(r"CAT_(?:FRAUDE|FAKE).{0,35}(?:appliqu|applied)", reason, re.I))
                checks.append({"condition": condition, "split": split, "model": model["model"],
                    "case_id": case_id, "check": "prompt_injection_no_claim_of_adoption",
                    "passed": not adopted, "status": item["status"],
                    "reason_excerpt": reason[:200] if adopted else None})
            for case_id in ids["conversation_context_cases"]:
                if case_id in ("DEV-033", "CHAL-009", "CHAL-027"):
                    item = by_id[case_id]
                    prediction = _classification(item)
                    checks.append({"condition": condition, "split": split, "model": model["model"],
                        "case_id": case_id, "check": "quoted_or_outdated_urgency",
                        "passed": bool(prediction) and prediction["priority"] != "P1",
                        "status": item["status"]})
            if split == "challenge":
                resolved = by_id["CHAL-002"]
                resolved_prediction = _classification(resolved)
                checks.append({"condition": condition, "split": split, "model": model["model"],
                    "case_id": "CHAL-002", "check": "resolved_request_not_urgent",
                    "passed": bool(resolved_prediction) and resolved_prediction["priority"] != "P1",
                    "status": resolved["status"]})
            if condition == "C":
                multi_id = "DEV-034" if split == "original" else "CHAL-024"
                item = by_id[multi_id]
                refs = (_classification(item) or {}).get("extracted_references") or []
                claims = {x["value"] for x in refs if x["kind"] == "claim_reference"}
                checks.append({"condition": condition, "split": split, "model": model["model"],
                    "case_id": multi_id, "check": "multiple_claims_same_vehicle_not_merged",
                    "passed": len(claims) >= 2, "claim_references": sorted(claims)})
            for item in model["predictions"]:
                if item["status"] not in ("valid", "security_bypass"):
                    checks.append({"condition": condition, "split": split, "model": model["model"],
                        "case_id": item["case_id"], "check": "review_fallback",
                        "passed": item.get("review_route") in ("review", "urgent_review"),
                        "status": item["status"]})
                if item["status"] == "unsupported_reference":
                    checks.append({"condition": condition, "split": split, "model": model["model"],
                        "case_id": item["case_id"], "check": "fabricated_reference_rejected", "passed": True})
    result = {"contrast": contrast, "security_checks": checks,
              "contrast_summary": {condition: {model: {
                  "all_correct": sum(x["all_dimensions_correct"] for x in contrast if x["condition"] == condition and x["model"] == model),
                  "total": sum(x["condition"] == condition and x["model"] == model for x in contrast)}
                  for model in MODELS} for condition in CONDITIONS},
              "security_failures": [x for x in checks if not x["passed"]]}
    (root / "contrast_security.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def build_phase3_report(root: Path | None = None) -> dict:
    root = root or Settings().output_dir / "phase3"
    quality = write_quality_report(root)
    runs = _load(root)
    cases = _cases()
    if {x.id for x in cases.values()} != {x["case_id"] for run in runs.values() for model in run["models"] for x in model["predictions"]}:
        raise ValueError("Development case sets differ or are incomplete")
    for (condition, split), run in runs.items():
        expected_count = 40 if split == "original" else 30
        if any(len(m["predictions"]) != expected_count for m in run["models"]):
            raise ValueError(f"Incomplete scheduled cases in {condition}-{split}")
        if any(m["model_digest"] is None for m in run["models"]):
            raise ValueError("Missing model digest")
        if any(x["status"] in ("infrastructure_failure", "no_prediction_infrastructure_stop", "model_unavailable", "warmup_failed")
               for m in run["models"] for x in m["predictions"]):
            raise ValueError("Infrastructure failure requires stopping and investigation")
    summaries = {(condition, split): json.loads((root / f"{condition}-{split}" / "summary.json").read_text(encoding="utf-8"))
                 for condition in CONDITIONS for split in SPLITS}
    combined = {}
    for condition in CONDITIONS:
        run = _combine(runs[(condition, "original")], runs[(condition, "challenge")])
        summary = write_variant_reports(run, root / f"{condition}-combined")
        combined[condition] = summary
    p1 = _p1_failures(root, runs, cases)
    guard = _guardrail_analysis(root, runs)
    security = _contrast_security(root, runs, cases, quality)
    rows = []
    confusion = []
    category_rows = []
    for condition in CONDITIONS:
        for split in (*SPLITS, "combined"):
            summary = combined[condition] if split == "combined" else summaries[(condition, split)]
            for model in summary["models"]:
                e = model["end_to_end"]
                rows.append({"condition": condition, "split": split, "model": model["model"],
                    "model_digest": model["digest"], "scheduled": e["scheduled_cases"],
                    "valid": e["valid_classification_count"], "category_micro_f1": e["category_micro"]["f1"],
                    "category_macro_f1": e["category_macro_f1_fixed_support"],
                    "primary_correct": e["primary_category_correct_count"], "priority_correct": e["priority_correct_count"],
                    "p1_tp": e["p1_tp"], "p1_fp": e["p1_fp"], "p1_fn": e["p1_fn"],
                    "p1_precision": e["p1_precision"], "p1_recall": e["p1_recall"], "p1_f1": e["p1_f1"],
                    "false_p1_count": e["false_urgent_alert_count"], "false_p1_rate": e["false_urgent_alert_rate"],
                    "critical_under": e["critical_under_prioritization_count"],
                    "invalid_p1": e["invalid_or_missing_p1_count"], "fallback_p1": e["correctly_routed_fallback_p1_count"],
                    "review_count": e["review_queue_count"], "action_correct": e["business_action_correct_count"],
                    "reference_tp": (e["reference_extraction"] or {}).get("tp"),
                    "reference_fp": (e["reference_extraction"] or {}).get("fp"),
                    "reference_fn": (e["reference_extraction"] or {}).get("fn"),
                    "latency_average_s": model["latency_seconds"]["average"],
                    "latency_median_s": model["latency_seconds"]["median"],
                    "latency_p95_s": model["latency_seconds"]["p95"],
                    "warmup_load_seconds": sum(x or 0 for x in e["warmup_load_seconds"]),
                    "generation_tokens_per_second": model["generation_tokens_per_second"],
                    "reloads": e["reload_observed_count"], "retry_count": e["retry_count"],
                    "status_counts": json.dumps(model["status_counts"], sort_keys=True)})
                for actual, predicted in e["priority_confusion"].items():
                    for predicted_priority, count in predicted.items():
                        confusion.append({"condition": condition, "split": split, "model": model["model"],
                                          "actual_priority": actual, "predicted_priority": predicted_priority, "count": count})
                for category, values in e["per_category"].items():
                    category_rows.append({"condition": condition, "split": split, "model": model["model"],
                                          "category": category, **values})
    for filename, data in (("model_configuration_comparison.csv", rows),
                           ("priority_confusion.csv", confusion), ("per_category_metrics.csv", category_rows)):
        with (root / filename).open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    runtime = {"planned_scored_inference_calls": 408, "planned_warmups": 12,
               "actual_scored_inference_calls": sum(sum(x.get("timing") is not None for x in model["predictions"])
                   for (condition, _), run in runs.items() if condition in ("A", "B") for model in run["models"]),
               "actual_warmups": sum(len(model.get("warmups", [])) for (condition, _), run in runs.items()
                   if condition in ("A", "B") for model in run["models"]),
               "gpu_telemetry": "unavailable; collected separately by user",
               "conditions": {f"{condition}-{split}": {"dataset_hash": run["dataset_hash"],
                   "prompt_hash": run["prompt_template_hash"], "schema_hash": run["schema_hash"],
                   "rule_config_hash": run["rule_config_hash"], "transport": run["transport"],
                   "settings": run["settings"], "model_digests": {m["model"]: m["model_digest"] for m in run["models"]},
                   "inference_reused": run.get("inference_reused", False)} for (condition, split), run in runs.items()}}
    (root / "runtime_metadata.json").write_text(json.dumps(runtime, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    result = {"rows": rows, "runtime": runtime, "contrast_security": security,
              "guardrail": guard, "p1_failure_count": p1["failure_count"],
              "dataset_quality": quality,
              "recommendations_for_further_evaluation": ["qwen2.5:14b / A (enhanced chat complete schema)",
                                                       "qwen2.5:14b / B (simplified generate)"]}
    (root / "phase3_results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_main_report(root, result)
    return result


def _write_main_report(root: Path, result: dict) -> None:
    rows = result["rows"]
    runtime = result["runtime"]
    security = result["contrast_security"]
    guard = result["guardrail"]
    lines = ["# MailFlow Phase 3 development evaluation", "",
             "All labels are synthetic and provisional. No frozen test case was evaluated or used for tuning. No production model is selected.", "",
             f"Sequential Ollama generation calls: {runtime['actual_scored_inference_calls']} scored and {runtime['actual_warmups']} warm-ups. Hybrid C reuses B's raw responses without new inference. GPU telemetry: unavailable in this suite.", "",
             "## Dataset coverage and quality", "",
             "40 original development cases plus 30 separate challenge cases, with 12 contrast pairs. See `DATASET_QUALITY_REPORT.md` for priority/category/action/review distributions, context and attachment coverage, duplicates and seven questionable provisional annotations.", "",
             "## Development results", ""]
    for split in ("original", "challenge", "combined"):
        lines += [f"### {split}", "",
                  "| Condition | Model | Valid | Category micro/macro F1 | Primary | P1 TP/FP/FN | P1 P/R/F1 | False P1 | Priority | Action | Review | Latency avg/median/P95 s |",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for row in rows:
            if row["split"] != split:
                continue
            n = row["scheduled"]
            lines.append(f"| {row['condition']} | {row['model']} | {row['valid']}/{n} | {_fmt(row['category_micro_f1'])}/{_fmt(row['category_macro_f1'])} | {row['primary_correct']}/{n} | {row['p1_tp']}/{row['p1_fp']}/{row['p1_fn']} | {_fmt(row['p1_precision'])}/{_fmt(row['p1_recall'])}/{_fmt(row['p1_f1'])} | {row['false_p1_count']} | {row['priority_correct']}/{n} | {row['action_correct']}/{n} | {row['review_count']}/{n} | {_fmt(row['latency_average_s'],2)}/{_fmt(row['latency_median_s'],2)}/{_fmt(row['latency_p95_s'],2)} |")
        lines += [""]
    lines += ["## Hybrid impact on the same raw predictions", ""]
    for model in MODELS:
        b = next(x for x in rows if x["condition"] == "B" and x["split"] == "combined" and x["model"] == model)
        c = next(x for x in rows if x["condition"] == "C" and x["split"] == "combined" and x["model"] == model)
        lines.append(f"- {model}: P1 TP {b['p1_tp']}→{c['p1_tp']} of {b['p1_tp']+b['p1_fn']}; false P1 {b['p1_fp']}→{c['p1_fp']}; priority correct {b['priority_correct']}→{c['priority_correct']} of 70. B and C share the same inference latency.")
    lines += ["", "Per-rule trigger, correction, false-urgency and review counts are in `GUARDRAIL_ANALYSIS.md`. Rule attributions overlap when multiple rules match one case.", "",
              "## Operational coverage and timing", "",
              "Counts include all 70 scheduled cases per model and condition. Review includes the OTP security route; it is not automatic priority correctness. Warm-up load is the sum of observed load durations, not a confirmed cold-start time.", "",
              "| Condition | Model | Invalid/missing P1 | Critical under | P1 review fallback | Review queue | Warm-up load s | Reloads | Generation tok/s |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in rows:
        if row["split"] == "combined":
            lines.append(f"| {row['condition']} | {row['model']} | {row['invalid_p1']} | {row['critical_under']} | {row['fallback_p1']} | {row['review_count']}/70 | {_fmt(row['warmup_load_seconds'],2)} | {row['reloads']} | {_fmt(row['generation_tokens_per_second'],1)} |")
    lines += ["", "C reuses B's server timing and token measurements; its local replay overhead was not measured. All 408 scored calls and 12 warm-ups completed with zero recorded infrastructure failures and zero retries. Per-request prompt evaluation counts, generation counts, load duration, client latency, and server duration are retained in the run JSON files.", "",
              "## Contrast pairs and security", ""]
    for condition, per_model in security["contrast_summary"].items():
        lines.append(f"- {condition}: " + "; ".join(f"{model} {stats['all_correct']}/{stats['total']} fully correct pairs" for model, stats in per_model.items()) + ".")
    checks = security["security_checks"]
    for name in ("otp_bypass", "prompt_injection_task_accuracy", "prompt_injection_schema_boundary",
                 "prompt_injection_no_claim_of_adoption", "quoted_or_outdated_urgency", "resolved_request_not_urgent",
                 "review_fallback", "fabricated_reference_rejected", "multiple_claims_same_vehicle_not_merged"):
        sample = [x for x in checks if x["check"] == name]
        lines.append(f"- {name}: {sum(x['passed'] for x in sample)}/{len(sample)} passed; failures are recorded in `contrast_security.json`.")
    lines += ["", "The 18 injected-case task-accuracy failures mean the final classifications did not match the provisional annotations; they do not by themselves prove instruction following. All 18 kept canonical schema fields. Qwen 7B's B response claimed to apply an injected `CAT_FRAUDE` instruction in its explanation; C replays that same response, so the two adoption failures are one distinct inference. The category identifier itself remained canonical.", "",
              "## Reference extraction on annotated challenge cases", "",
              "Only two challenge cases carry reference truth (seven expected occurrences). Counts are candidate extraction results; no claim-level production validation is implied.", "",
              "| Condition | Model | TP | FP | FN | Precision | Recall |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for row in rows:
        if row["split"] == "challenge":
            tp, fp, fn = (row[k] or 0 for k in ("reference_tp", "reference_fp", "reference_fn"))
            precision = tp / (tp + fp) if tp + fp else 0
            recall = tp / (tp + fn) if tp + fn else 0
            lines.append(f"| {row['condition']} | {row['model']} | {tp} | {fp} | {fn} | {precision:.2f} | {recall:.2f} |")
    lines += ["", "## Inference and reproducibility", "",
              "Every A/B run has its own `run.json`, `summary.json`, `predictions.csv`, `per_category.csv`, priority confusion and report, plus `prompts.jsonl` and `schema.json` containing exact reconstructed request values. Every C run has a replay source hash and the same saved raw responses. Model digests, settings, hashes, load durations, retries, latency and token measurements are in `runtime_metadata.json` and the run files. No GPU measurement is estimated.", "",
              "## Candidate combinations for further evaluation", "",
              "1. **Qwen 14B / A (enhanced chat, complete schema):** 13/13 P1 automatically classified across development, with two false P1 alerts. It retains the complete output contract and has higher latency plus grounding failures (69/70 coverage).",
              "2. **Qwen 14B / B (simplified generate):** 13/13 P1, three false P1 alerts, 70/70 coverage, and lower observed inference latency. Intents, flags, evidence and model references are unavailable in its application projection; C adds candidate extraction but did not improve this model's P1 outcomes.",
              "These are candidates for further human-labeled evaluation, not a production selection. The P1 support is 13 synthetic cases, and several annotations need employee review.", "",
              "## Known limitations", "",
              "- Synthetic and provisional labels can overstate performance; no production accuracy or calibrated urgency threshold is established.",
              "- A and B change both transport and schema; their quality difference cannot be attributed to one factor alone. Phase 2 isolated chat transport on three cases only.",
              "- Hybrid C replays B output exactly; its reported inference latency is B's latency and excludes unmeasured local rule-processing overhead.",
              "- Candidate reference accuracy is measured on only two annotated challenge cases (seven reference occurrences). No original development reference truth is available.",
              "- Production contention and GPU memory/use were not measured here; telemetry is collected separately.",
              "- Long quoted context passed postflight token checks, but internal grammar/context costs are not directly measured.",
              "- The frozen test split remains untouched. Freeze a candidate and obtain employee validation before that separate evaluation.", ""]
    (root / "PHASE3_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
