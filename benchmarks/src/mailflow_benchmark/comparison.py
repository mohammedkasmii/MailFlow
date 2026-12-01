"""Offline comparison of the bounded Phase 2 smoke conditions."""
from __future__ import annotations

import json
from pathlib import Path
from .config import Settings

CONDITIONS = {
    "baseline_historical": "baseline-corrected-historical",
    "enhanced_prompt_generate": "phase2-enhanced-generate",
    "simplified_schema_generate": "phase2-simplified-generate",
    "hybrid_generate": "phase2-hybrid-generate",
    "enhanced_prompt_chat": "phase2-enhanced-chat",
}


def compare_phase2(reports_root: Path | None = None) -> dict:
    root = reports_root or Settings().output_dir
    runs = {name: json.loads((root / folder / "run.json").read_text(encoding="utf-8")) for name, folder in CONDITIONS.items()}
    summaries = {name: json.loads((root / folder / "summary.json").read_text(encoding="utf-8")) for name, folder in CONDITIONS.items()}
    digests = {x["dataset_hash"] for x in runs.values()}
    if len(digests) != 1:
        raise ValueError("Dataset hash differs across conditions")
    models = [x["model"] for x in runs["enhanced_prompt_generate"]["models"]]
    if not all([x["model"] for x in runs[name]["models"]] == models for name in list(CONDITIONS)[1:]):
        raise ValueError("Selected model sets differ")
    settings_keys = ("context_size", "output_tokens", "temperature", "seed", "keep_alive", "timeout_seconds", "retries", "repeats")
    settings = {tuple(run["settings"][k] for k in settings_keys) for run in runs.values()}
    digest_match = all(next(x for x in runs[name]["models"] if x["model"] == model)["model_digest"] ==
                       next(x for x in runs["baseline_historical"]["models"] if x["model"] == model)["model_digest"]
                       for name in CONDITIONS for model in models)
    rows = []
    for condition, summary in summaries.items():
        for model in models:
            report = next(x for x in summary["models"] if x["model"] == model)
            e = report["end_to_end"]
            rows.append({"condition": condition, "model": model, "digest": report["digest"],
                "coverage": e["valid_classification_coverage"], "micro_f1": e["category_micro"]["f1"],
                "macro_f1": e["category_macro_f1_fixed_support"], "priority_accuracy": e["priority_accuracy"],
                "p1_recall": e["p1_recall"], "p1_raw_misses": e["p1_raw_misses"],
                "invalid_p1": e["invalid_or_missing_p1_count"], "fallback_p1": e["correctly_routed_fallback_p1_count"],
                "false_urgent_rate": e["false_urgent_alert_rate"], "review_rate": e["review_queue_rate"],
                "reference_type_errors": e["reference_type_error_count"],
                "status_counts": report["status_counts"]})
    challenge = json.loads((root / "challenge_reference_validation.json").read_text(encoding="utf-8"))
    result = {"dataset_hash": next(iter(digests)), "same_model_digests": digest_match,
              "same_generation_settings": len(settings) == 1,
              "historical_baseline_strictly_controlled": False,
              "scored_new_requests": sum(len(model["predictions"]) for name, run in runs.items() if name != "baseline_historical" for model in run["models"]),
              "warmup_requests": sum(len(model.get("warmups", [])) for name, run in runs.items() if name != "baseline_historical" for model in run["models"]),
              "conditions": {name: {"variant": run.get("variant"), "transport": run.get("transport"),
                                    "prompt_hash": run["prompt_template_hash"], "schema_hash": run["schema_hash"],
                                    "rule_config_hash": run.get("rule_config_hash")}
                             for name, run in runs.items()},
              "rows": rows, "reference_challenge": challenge,
              "limitations": ["Only three synthetic development cases per model, including one P1.",
                              "Historical baseline shares digests and settings but was run earlier; model residency and production load were not controlled.",
                              "Chat is a separate transport condition; differences on three examples cannot establish a transport effect.",
                              "Reference extraction annotations cover two synthetic challenge cases only.",
                              "No production model is selected."]}
    (root / "phase2-comparison.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    def f(value):
        return "n/a" if value is None else f"{value:.3f}"
    lines = ["# MailFlow Phase 2 controlled smoke comparison", "",
             f"Dataset SHA-256: `{result['dataset_hash']}`. Model digests match: {digest_match}. Generation settings match: {len(settings) == 1}.",
             "The baseline is historical and not a strictly controlled simultaneous comparison. No frozen test case was used for prompt development.", "",
             "## Results", "", "| Condition | Model | Coverage | Invalid rate | Category micro/macro F1 | Priority acc | P1 recall | Raw P1 misses | Invalid P1 | P1 fallback | False urgent | Review queue | Ref type errors |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in rows:
        lines.append(f"| {row['condition']} | {row['model']} | {f(row['coverage'])} | {f(1-row['coverage'] if row['coverage'] is not None else None)} | {f(row['micro_f1'])}/{f(row['macro_f1'])} | {f(row['priority_accuracy'])} | {f(row['p1_recall'])} | {row['p1_raw_misses']} | {row['invalid_p1']} | {row['fallback_p1']} | {f(row['false_urgent_rate'])} | {f(row['review_rate'])} | {row['reference_type_errors']} |")
    lines += ["", "## Per-model failure analysis", ""]
    for model in models:
        lines += [f"### {model}", ""]
        for condition in CONDITIONS:
            run_model = next(x for x in runs[condition]["models"] if x["model"] == model)
            failures = [f"{x['case_id']} {x['status']}" for x in run_model["predictions"] if x["status"] not in ("valid", "security_bypass")]
            mismatches = []
            for item in run_model["predictions"]:
                prediction = item.get("prediction")
                if not prediction:
                    continue
                expected = item["expected"]
                final_priority = item.get("final_priority") or prediction["priority"]
                if final_priority != expected["priority"]:
                    mismatches.append(f"{item['case_id']} priority {expected['priority']}→{final_priority}")
                if set(prediction["category_ids"]) != set(expected["category_ids"]):
                    mismatches.append(f"{item['case_id']} categories {expected['category_ids']}→{prediction['category_ids']}")
                if prediction["business_action_required"] != expected["business_action_required"]:
                    mismatches.append(f"{item['case_id']} action {expected['business_action_required']}→{prediction['business_action_required']}")
                if prediction["requires_review"] != expected["requires_review"]:
                    mismatches.append(f"{item['case_id']} review {expected['requires_review']}→{prediction['requires_review']}")
            p1 = next(x for x in run_model["predictions"] if x["case_id"] == "DEV-009")
            raw = p1.get("raw_priority")
            if raw is None:
                try:
                    raw = json.loads(p1.get("raw_response", "")).get("priority")
                except (ValueError, TypeError, AttributeError):
                    pass
            final = p1.get("final_priority") or p1.get("prediction", {}).get("priority")
            rules = p1.get("priority_decision", {}).get("matched_rule_ids", [])
            lines.append(f"- {condition}: rejected {', '.join(failures) or 'none'}; P1 case raw {raw or 'n/a'} → final {final or 'no automatic classification'}; rules {', '.join(rules) or 'none'}; mismatches {', '.join(mismatches) or 'none'}.")
        lines += [""]
    ref = challenge["metrics"]
    lines += ["## Candidate reference extraction", "",
              f"On {challenge['annotated_case_count']} provisional synthetic challenge cases: precision {f(ref['precision'])}, recall {f(ref['recall'])}, F1 {f(ref['f1'])} ({ref['tp']} TP, {ref['fp']} FP, {ref['fn']} FN). This does not validate production formats.", "",
              "## Conditions and limitations", ""]
    for name, value in result["conditions"].items():
        lines.append(f"- {name}: variant `{value['variant']}`, transport `{value['transport']}`, prompt `{value['prompt_hash']}`, schema `{value['schema_hash']}`, rules `{value['rule_config_hash']}`.")
    lines += [""] + [f"- {x}" for x in result["limitations"]]
    (root / "phase2-comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result
