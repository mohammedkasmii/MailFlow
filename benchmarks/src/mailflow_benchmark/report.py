from __future__ import annotations

import csv
import json
from pathlib import Path
from .catalog import Catalog
from .metrics import summarize


def write_reports(run: dict, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = summarize(run, Catalog())
    (output_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (output_dir / "predictions.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["model", "case_id", "repeat", "status", "expected_primary", "predicted_primary", "expected_priority", "predicted_priority", "latency_seconds", "error"])
        writer.writeheader()
        for model in run["models"]:
            for item in model["predictions"]:
                prediction = item.get("prediction", {})
                writer.writerow({"model": model["model"], "case_id": item["case_id"], "repeat": item["repeat"],
                    "status": item["status"], "expected_primary": item["expected"]["primary_category_id"],
                    "predicted_primary": prediction.get("primary_category_id", ""),
                    "expected_priority": item["expected"]["priority"], "predicted_priority": prediction.get("priority", ""),
                    "latency_seconds": item.get("timing", {}).get("client_latency_seconds", ""), "error": item.get("error", "")})
    with (output_dir / "per_category.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["model", "category", "support", "precision", "recall", "f1", "tp", "fp", "fn"])
        writer.writeheader()
        for model in summary["models"]:
            for category, metrics in model["per_category"].items():
                writer.writerow({"model": model["model"], "category": category, **metrics})
    lines = ["# MailFlow synthetic Ollama benchmark", "", f"Mode: {run['mode']} | Dataset SHA-256: `{run['dataset_hash']}` | Prompt SHA-256: `{run['prompt_template_hash']}` | Schema SHA-256: `{run.get('schema_hash', 'n/a')}`", "",
             "All annotations are synthetic and provisional. These results do not establish production accuracy.", "",
             "## Model comparison", "", "| Model | Status | Valid / total | Micro-F1 | Macro-F1 | P1 recall | Unscored P1 | Critical misses | P95 s |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for m in summary["models"]:
        lines.append(f"| {m['model']} | {m['status']} | {m['valid_count']}/{m['sample_count']} | {_fmt(m['micro']['f1'])} | {_fmt(m['macro_f1_supported'])} | {_fmt(m['p1']['recall'])} | {m['p1_unscored_cases']} | {m['critical_under_prioritization_count']} | {_fmt(m['latency_seconds']['p95'])} |")
    for m in summary["models"]:
        lines += ["", f"## {m['model']}", "", f"Primary accuracy: {_fmt(m['primary_category_accuracy'])}; priority accuracy: {_fmt(m['priority_accuracy'])}; action accuracy: {_fmt(m['business_action_accuracy'])} ({m['business_action_sample_count']} known); review F1: {_fmt(m['review']['f1'])}.",
                  f"P1 cases: {m['p1_total_cases']}; unscored P1 cases: {m['p1_unscored_cases']}; P1 precision: {_fmt(m['p1']['precision'])}.",
                  f"Invalid JSON rate: {_fmt(m['invalid_json_rate'])}; schema violation rate: {_fmt(m['schema_violation_rate'])}; unsupported references: {m['unsupported_reference_count']}.",
                  f"Cold start: {_fmt((m['cold_start'] or {}).get('client_latency_seconds'))} s; warm latency average/median/P95: {_fmt(m['latency_seconds']['average'])}/{_fmt(m['latency_seconds']['median'])}/{_fmt(m['latency_seconds']['p95'])} s; generation rate: {_fmt(m['generation_tokens_per_second'])} tokens/s; prompt/generation tokens: {m['prompt_tokens_total']}/{m['generation_tokens_total']}.",
                  "", "### Priority confusion (actual rows, predicted columns)", "", "| Actual | P1 | P2 | P3 | P4 |", "|---|---:|---:|---:|---:|"]
        for actual, row in m["priority_confusion"].items():
            lines.append("| " + actual + " | " + " | ".join(str(row[p]) for p in ("P1", "P2", "P3", "P4")) + " |")
        lines += ["", "### Per-category performance", "", "| Category | Support scored/total | Precision | Recall | F1 |", "|---|---:|---:|---:|---:|"]
        for category, values in m["per_category"].items():
            lines.append(f"| {category} | {values['support']}/{m['dataset_category_support'][category]} | {_fmt(values['precision'])} | {_fmt(values['recall'])} | {_fmt(values['f1'])} |")
        lines += ["", "### Critical mistakes", ""]
        lines += [f"- {x['case_id']}: {x['expected']} → {x['predicted']}" for x in m["critical_mistakes"]] or ["None observed in valid predictions."]
        lines += ["", "### Failed or invalid responses", ""]
        lines += [f"- {x['case_id']}: {x['status']} — {x['error'][:180]}" for x in m["failed_or_invalid"]] or ["None observed."]
    lines += ["", "## Representative disagreements", ""]
    lines += [f"- {x['case_id']}: " + "; ".join(f"{a}: {b}, {c}" for a, b, c in x["predictions"]) for x in summary["representative_disagreements"]] or ["None observed."]
    lines += ["", "## Candidates for further evaluation", "", ", ".join(summary["recommended_for_further_evaluation"]) or "No valid candidate yet.", "", "## Limitations", ""]
    lines += [f"- {x}" for x in summary["limitations"]]
    (output_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def _fmt(value):
    return "n/a" if value is None else f"{value:.3f}"
