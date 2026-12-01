from __future__ import annotations

import math
import statistics
from typing import Any
from .catalog import Catalog


def _prf(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": precision, "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
            "tp": tp, "fp": fp, "fn": fn}


def _percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    low = math.floor(position)
    high = math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def summarize(run: dict, catalog: Catalog) -> dict:
    reports = []
    for model in run["models"]:
        items = model["predictions"]
        valid = [x for x in items if x["status"] == "valid"]
        counts = {status: sum(x["status"] == status for x in items) for status in sorted({x["status"] for x in items})}
        classes = {}
        for category in catalog.category_ids:
            tp = sum(category in x["expected"]["category_ids"] and category in x["prediction"]["category_ids"] for x in valid)
            fp = sum(category not in x["expected"]["category_ids"] and category in x["prediction"]["category_ids"] for x in valid)
            fn = sum(category in x["expected"]["category_ids"] and category not in x["prediction"]["category_ids"] for x in valid)
            classes[category] = {**_prf(tp, fp, fn), "support": tp + fn}
        micro = _prf(sum(c["tp"] for c in classes.values()), sum(c["fp"] for c in classes.values()), sum(c["fn"] for c in classes.values()))
        if not valid:
            for values in [micro, *classes.values()]:
                values.update(precision=None, recall=None, f1=None)
        supported = [v["f1"] for v in classes.values() if v["support"]]
        priority_matrix = {p: {q: 0 for q in catalog.priority_ids} for p in catalog.priority_ids}
        for item in valid:
            priority_matrix[item["expected"]["priority"]][item["prediction"]["priority"]] += 1
        p1 = _prf(priority_matrix["P1"]["P1"], sum(priority_matrix[p]["P1"] for p in catalog.priority_ids if p != "P1"), sum(priority_matrix["P1"][p] for p in catalog.priority_ids if p != "P1"))
        if p1["tp"] + p1["fn"] == 0:
            p1["recall"] = None
            p1["f1"] = None
        if p1["tp"] + p1["fp"] == 0:
            p1["precision"] = None
            p1["f1"] = None
        action_known = [x for x in valid if x["expected"]["business_action_required"] is not None]
        review = _prf(sum(x["expected"]["requires_review"] and x["prediction"]["requires_review"] for x in valid),
                      sum(not x["expected"]["requires_review"] and x["prediction"]["requires_review"] for x in valid),
                      sum(x["expected"]["requires_review"] and not x["prediction"]["requires_review"] for x in valid))
        if not valid:
            review.update(precision=None, recall=None, f1=None)
        timing = [x["timing"] for x in items if "timing" in x]
        latency = [x["client_latency_seconds"] for x in timing if x.get("client_latency_seconds") is not None]
        generated = sum(x.get("generation_tokens") or 0 for x in timing)
        generation_seconds = sum(x.get("generation_seconds") or 0 for x in timing)
        critical = [x for x in valid if x["expected"]["priority"] == "P1" and x["prediction"]["priority"] != "P1"]
        failures = [{"case_id": x["case_id"], "repeat": x["repeat"], "status": x["status"], "error": x.get("error", ""),
                     "grounding_issues": x.get("grounding_issues", [])} for x in items if x["status"] != "valid"]
        all_p1 = [x for x in items if x["expected"]["priority"] == "P1"]
        reports.append({"model": model["model"], "digest": model["model_digest"], "status": model["status"],
            "sample_count": len(items), "valid_count": len(valid), "status_counts": counts,
            "semantic_sample_count": len(valid), "category_support": {k: v["support"] for k, v in classes.items()},
            "dataset_category_support": {k: sum(k in x["expected"]["category_ids"] for x in items) for k in catalog.category_ids},
            "per_category": classes, "micro": micro, "macro_f1_supported": statistics.mean(supported) if supported else None,
            "primary_category_accuracy": _accuracy(valid, "primary_category_id"),
            "priority_accuracy": _accuracy(valid, "priority"), "priority_confusion": priority_matrix,
            "p1": p1, "p1_total_cases": len(all_p1),
            "p1_unscored_cases": sum(x["status"] != "valid" for x in all_p1),
            "critical_under_prioritization_count": len(critical),
            "critical_mistakes": [{"case_id": x["case_id"], "expected": x["expected"]["priority"],
                                    "predicted": x["prediction"]["priority"]} for x in critical],
            "business_action_accuracy": sum(x["expected"]["business_action_required"] == x["prediction"]["business_action_required"] for x in action_known) / len(action_known) if action_known else None,
            "business_action_sample_count": len(action_known), "review": review,
            "review_accuracy": _accuracy(valid, "requires_review"),
            "invalid_json_rate": counts.get("invalid_json", 0) / len(items) if items else None,
            "schema_violation_rate": counts.get("schema_violation", 0) / len(items) if items else None,
            "unsupported_reference_count": counts.get("unsupported_reference", 0),
            "failed_or_invalid": failures,
            "latency_seconds": {"average": statistics.mean(latency) if latency else None,
                                "median": statistics.median(latency) if latency else None,
                                "p95": _percentile(latency, .95)},
            "cold_start": model.get("cold_start"),
            "warm_inference_seconds_average": statistics.mean(latency) if latency else None,
            "prompt_tokens_total": sum(x.get("prompt_tokens") or 0 for x in timing),
            "generation_tokens_total": generated,
            "generation_tokens_per_second": generated / generation_seconds if generation_seconds else None})
    disagreements = []
    by_case = {}
    for model in run["models"]:
        for item in model["predictions"]:
            if item["status"] == "valid" and item["repeat"] == 1:
                by_case.setdefault(item["case_id"], []).append((model["model"], item["prediction"]["priority"], item["prediction"]["primary_category_id"]))
    for case_id, entries in by_case.items():
        if len(set((x[1], x[2]) for x in entries)) > 1:
            disagreements.append({"case_id": case_id, "predictions": entries})
    # Candidates require both urgent recall and few critical errors; synthetic scores are only triage.
    candidates = [x["model"] for x in sorted(reports, key=lambda x: (
        -(x["p1"]["recall"] if x["p1"]["tp"] + x["p1"]["fn"] else -1),
        x["critical_under_prioritization_count"], -((x["micro"]["f1"] or 0)),
        -x["valid_count"])) if x["valid_count"]]
    return {"metadata": {k: run[k] for k in ("mode", "dataset_hash", "prompt_template_hash", "schema_hash", "settings", "annotation_status", "gpu_telemetry") if k in run},
            "models": reports, "representative_disagreements": disagreements[:10],
            "recommended_for_further_evaluation": candidates[:2],
            "limitations": ["Synthetic, provisional labels; no independently validated production accuracy.",
                            "Small P1 and rare-category support; results must not set production thresholds.",
                            "GPU telemetry unavailable over the Ollama API."]}


def _accuracy(items: list[dict], field: str) -> float | None:
    return sum(x["expected"][field] == x["prediction"][field] for x in items) / len(items) if items else None
