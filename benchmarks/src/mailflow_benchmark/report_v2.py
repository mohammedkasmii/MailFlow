"""Variant reports with conditional and end-to-end results side by side."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from .metrics_v2 import MISSING, PRIORITIES, summarize_e2e, _raw_priority


def _f(value) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def write_variant_reports(run: dict, destination: Path) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    summary = summarize_e2e(run)
    (destination / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (destination / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (destination / "predictions.csv").open("w", encoding="utf-8", newline="") as file:
        fields = ("model", "case_id", "repeat", "status", "expected_primary", "predicted_primary",
                  "expected_priority", "raw_priority", "final_priority", "review_route", "client_seconds",
                  "load_seconds", "retry_count", "prompt_tokens", "generation_tokens", "context_status", "error")
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for model in run["models"]:
            for item in model["predictions"]:
                timing = item.get("timing", {})
                prediction = item.get("prediction", {})
                writer.writerow({"model": model["model"], "case_id": item["case_id"], "repeat": item["repeat"],
                    "status": item["status"], "expected_primary": item["expected"]["primary_category_id"],
                    "predicted_primary": prediction.get("primary_category_id"),
                    "expected_priority": item["expected"]["priority"], "raw_priority": _raw_priority(item),
                    "final_priority": item.get("final_priority", prediction.get("priority")),
                    "review_route": item.get("review_route"), "client_seconds": timing.get("client_latency_seconds"),
                    "load_seconds": timing.get("load_seconds"), "retry_count": timing.get("retry_count"),
                    "prompt_tokens": timing.get("prompt_tokens"), "generation_tokens": timing.get("generation_tokens"),
                    "context_status": item.get("context_postflight"), "error": item.get("error")})
    with (destination / "per_category.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=("model", "category", "support", "precision", "recall", "f1", "tp", "fp", "fn"))
        writer.writeheader()
        for model in summary["models"]:
            for category, values in model["end_to_end"]["per_category"].items():
                writer.writerow({"model": model["model"], "category": category, **values})
    m = summary["metadata"]
    lines = ["# MailFlow controlled benchmark", "",
             f"Mode: {m['mode']} | Variant: {m.get('variant', 'baseline')} | Transport: {m.get('transport', 'generate')} | Historical baseline: {m.get('historical_baseline', False)}", "",
             f"Dataset SHA-256: `{m['dataset_hash']}`  ", f"Prompt SHA-256: `{m['prompt_template_hash']}`  ",
             f"Schema SHA-256: `{m['schema_hash']}`  ", f"Rule config SHA-256: `{m.get('rule_config_hash', 'n/a')}`", "",
             "Synthetic provisional annotations; this report does not establish production accuracy.", "",
             "## End-to-end model comparison", "",
             "| Model | Digest | Valid coverage | Category micro/macro F1 | Primary acc | Priority acc | P1 recall | Invalid P1 | P1 fallback | False urgent rate | Review rate |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for model in summary["models"]:
        e = model["end_to_end"]
        lines.append(f"| {model['model']} | `{(model['digest'] or 'n/a')[:12]}` | {_f(e['valid_classification_coverage'])} | {_f(e['category_micro']['f1'])}/{_f(e['category_macro_f1_fixed_support'])} | {_f(e['primary_category_accuracy'])} | {_f(e['priority_accuracy'])} | {_f(e['p1_recall'])} | {e['invalid_or_missing_p1_count']} | {e['correctly_routed_fallback_p1_count']} | {_f(e['false_urgent_alert_rate'])} | {_f(e['review_queue_rate'])} |")
    for model, source in zip(summary["models"], run["models"]):
        e = model["end_to_end"]
        lines += ["", f"## {model['model']}", "",
                  f"Full model digest: `{model['digest'] or 'unavailable'}`.",
                  f"Scheduled {e['scheduled_cases']}; valid {e['valid_classification_count']}; status counts `{json.dumps(model['status_counts'], sort_keys=True)}`.",
                  f"Conditional valid-only category micro-F1 {_f(model['micro']['f1'])}, primary accuracy {_f(model['primary_category_accuracy'])}, P1 recall {_f(model['p1']['recall'])}. These exclude rejected predictions.",
                  f"End-to-end critical under-prioritization {e['critical_under_prioritization_count']}; P1 raw misses {e['p1_raw_misses']}; invalid/missing P1 {e['invalid_or_missing_p1_count']}; correctly routed urgent-review P1 {e['correctly_routed_fallback_p1_count']}.",
                  f"End-to-end P1 TP/FP/FN {e['p1_tp']}/{e['p1_fp']}/{e['p1_fn']}; precision/recall/F1 {_f(e['p1_precision'])}/{_f(e['p1_recall'])}/{_f(e['p1_f1'])}; false urgent alerts {e['false_urgent_alert_count']}.",
                  f"Action three-state accuracy {_f(e['business_action_three_state_accuracy'])}; unsupported references {e['unsupported_reference_count']}; reference type errors {e['reference_type_error_count']}; unknown formats {e['reference_unknown_format_count']}; annotated reference extraction F1 {_f(e['reference_extraction']['f1'] if e['reference_extraction'] else None)} ({e['reference_extraction_annotated_cases']} cases).",
                  f"Warm-up client seconds {e['warmup_client_seconds']}; confirmed cold loads {e['confirmed_cold_loads']}; observed reloads {e['reload_observed_count']}; retries {e['retry_count']}; uncertain context {e['context_uncertain_count']}; overflow {e['context_overflow_count']}.",
                  f"Scored client latency average/median/P95 {_f(model['latency_seconds']['average'])}/{_f(model['latency_seconds']['median'])}/{_f(model['latency_seconds']['p95'])} s; server generation total {_f(e['server_generation_seconds_total'])} s; prompt/generation tokens {model['prompt_tokens_total']}/{model['generation_tokens_total']}; generation rate {_f(model['generation_tokens_per_second'])} tokens/s.",
                  "", "### Priority confusion (actual rows)", "",
                  "| Actual | P1 | P2 | P3 | P4 | INVALID/NO_PREDICTION |", "|---|---:|---:|---:|---:|---:|"]
        for actual in PRIORITIES:
            lines.append("| " + actual + " | " + " | ".join(str(e["priority_confusion"][actual][p]) for p in (*PRIORITIES, MISSING)) + " |")
        lines += ["", "### Per-category end-to-end performance", "", "| Category | Support | Precision | Recall | F1 |", "|---|---:|---:|---:|---:|"]
        for category, values in e["per_category"].items():
            if values["support"]:
                lines.append(f"| {category} | {values['support']} | {_f(values['precision'])} | {_f(values['recall'])} | {_f(values['f1'])} |")
        lines += ["", "Categories without ground-truth support: " + ", ".join(e["categories_without_ground_truth_support"]), "",
                  "### Raw versus final priority and failures", "",
                  "| Case | Status | Expected | Raw | Final | Review route | Rules |", "|---|---|---|---|---|---|---|"]
        for item in source["predictions"]:
            decision = item.get("priority_decision", {})
            lines.append(f"| {item['case_id']} | {item['status']} | {item['expected']['priority']} | {_raw_priority(item) or 'n/a'} | {item.get('final_priority') or item.get('prediction', {}).get('priority') or 'n/a'} | {item.get('review_route', decision.get('route', 'n/a'))} | {', '.join(decision.get('matched_rule_ids', []))} |")
        failures = [x for x in source["predictions"] if x["status"] not in ("valid", "security_bypass")]
        lines += ["", "### Invalid or missing classifications", ""]
        lines += [f"- {x['case_id']}: {x['status']}; {x.get('error', 'no model prediction')}; raw priority {_raw_priority(x) or 'n/a'}; route {x.get('review_route', 'n/a')}." for x in failures] or ["None in scheduled cases."]
        rejected = [(x["case_id"], x["rejected_references"]) for x in source["predictions"] if x.get("rejected_references")]
        if rejected:
            lines += ["", "### Rejected reference types", ""]
            lines += [f"- {case_id}: `{json.dumps(details, ensure_ascii=False)}`" for case_id, details in rejected]
    lines += ["", "## Limitations", ""] + [f"- {x}" for x in summary["limitations"]]
    if m.get("historical_baseline"):
        lines += ["- Historical run conditions and digests are preserved; comparison with a new live run is not strictly controlled unless they match."]
    (destination / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary
