"""End-to-end operational scoring alongside the original valid-only scores."""
from __future__ import annotations

import json
import statistics
from .catalog import Catalog
from .extraction import ReferenceExtractor
from .metrics import _prf, summarize as conditional_summary

PRIORITIES = ("P1", "P2", "P3", "P4")
MISSING = "INVALID_OR_NO_PREDICTION"
ACTION_STATES = ("true", "false", "unknown", "NO_PREDICTION")


def _raw_priority(item: dict) -> str | None:
    if item.get("raw_priority") in PRIORITIES:
        return item["raw_priority"]
    try:
        value = json.loads(item.get("raw_response", ""))
        return value.get("priority") if value.get("priority") in PRIORITIES else None
    except (TypeError, ValueError, AttributeError):
        return None


def _accepted(item: dict) -> bool:
    return item.get("status") in ("valid", "security_bypass") and isinstance(item.get("prediction"), dict)


def _action(value) -> str:
    return "unknown" if value is None else ("true" if value is True else "false")


def summarize_e2e(run: dict, catalog: Catalog | None = None) -> dict:
    catalog = catalog or Catalog()
    conditional = conditional_summary(run, catalog)
    extractor = ReferenceExtractor()
    for report, source in zip(conditional["models"], run["models"]):
        items = source["predictions"]
        total = len(items)
        accepted = [x for x in items if _accepted(x)]
        support = {c: sum(c in x["expected"]["category_ids"] for x in items) for c in catalog.category_ids}
        per_category = {}
        for category in catalog.category_ids:
            tp = sum(category in x["expected"]["category_ids"] and category in x["prediction"]["category_ids"] for x in accepted)
            fp = sum(category not in x["expected"]["category_ids"] and category in x["prediction"]["category_ids"] for x in accepted)
            fn = support[category] - tp
            per_category[category] = {**_prf(tp, fp, fn), "support": support[category]}
        micro = _prf(sum(v["tp"] for v in per_category.values()),
                     sum(v["fp"] for v in per_category.values()),
                     sum(v["fn"] for v in per_category.values()))
        supported = [x for x in per_category.values() if x["support"]]
        priority_matrix = {p: {q: 0 for q in (*PRIORITIES, MISSING)} for p in PRIORITIES}
        action_matrix = {state: {q: 0 for q in ACTION_STATES} for state in ACTION_STATES[:-1]}
        review_count = 0
        raw_misses = 0
        invalid_p1 = 0
        fallback_p1 = 0
        false_urgent = 0
        critical_under = 0
        reference_unsupported = 0
        reference_type_errors = 0
        reference_unknown = 0
        reference_ambiguous = 0
        reference_tp = reference_fp = reference_fn = 0
        reference_annotated_cases = 0
        for item in items:
            expected = item["expected"]
            prediction = item.get("prediction", {}) if _accepted(item) else {}
            final_priority = item.get("final_priority", prediction.get("priority")) if prediction else None
            if final_priority not in PRIORITIES:
                final_priority = None
            priority_matrix[expected["priority"]][final_priority or MISSING] += 1
            action_matrix[_action(expected["business_action_required"])][_action(prediction["business_action_required"]) if prediction else "NO_PREDICTION"] += 1
            if not prediction or prediction.get("requires_review") or item.get("review_route") in ("review", "urgent_review"):
                review_count += 1
            if expected["priority"] == "P1":
                raw_priority = _raw_priority(item)
                if raw_priority in PRIORITIES and raw_priority != "P1":
                    raw_misses += 1
                if not prediction:
                    invalid_p1 += 1
                    if item.get("review_route") == "urgent_review":
                        fallback_p1 += 1
                elif final_priority != "P1":
                    critical_under += 1
            elif final_priority == "P1":
                false_urgent += 1
            audit = item.get("reference_audit")
            if audit is None:
                try:
                    raw = json.loads(item.get("raw_response", ""))
                    refs = raw.get("extracted_references", []) if isinstance(raw, dict) else []
                    email = _email_for_item(run, item)
                    audit = extractor.audit_model_references(refs, email) if email else None
                except (TypeError, ValueError, AttributeError):
                    audit = None
            if audit:
                reference_unsupported += len(audit["unsupported"])
                reference_type_errors += len(audit["type_errors"])
                reference_unknown += len(audit["unknown_formats"])
            if prediction.get("extracted_references"):
                reference_ambiguous += sum(bool(x.get("ambiguous_types")) for x in prediction["extracted_references"])
            if "expected_references" in item:
                reference_annotated_cases += 1
                expected_refs = {(x["kind"], x["value"].casefold(), x["source"]) for x in item["expected_references"]}
                predicted_refs = {(x["kind"], x["value"].casefold(), x["source"]) for x in prediction.get("extracted_references", []) or []}
                reference_tp += len(expected_refs & predicted_refs)
                reference_fp += len(predicted_refs - expected_refs)
                reference_fn += len(expected_refs - predicted_refs)
        p1_total = sum(x["expected"]["priority"] == "P1" for x in items)
        non_p1 = total - p1_total
        p1_tp = priority_matrix["P1"]["P1"]
        p1_fp = sum(priority_matrix[p]["P1"] for p in PRIORITIES if p != "P1")
        p1_fn = p1_total - p1_tp
        p1_scores = _prf(p1_tp, p1_fp, p1_fn)
        primary_correct = sum(x["prediction"]["primary_category_id"] == x["expected"]["primary_category_id"] for x in accepted)
        priority_correct = sum((x.get("final_priority") or x["prediction"]["priority"]) == x["expected"]["priority"] for x in accepted)
        action_correct = sum(action_matrix[s][s] for s in ACTION_STATES[:-1])
        timings = [x["timing"] for x in items if x.get("timing")]
        warmups = source.get("warmups", [])
        if not warmups and source.get("cold_start"):
            warmups = [source["cold_start"]]
        report["end_to_end"] = {
            "scheduled_cases": total, "valid_classification_count": len(accepted),
            "valid_classification_coverage": len(accepted) / total if total else None,
            "per_category": per_category, "category_micro": micro,
            "category_macro_f1_fixed_support": statistics.mean(v["f1"] for v in supported) if supported else None,
            "fixed_support_categories": [c for c in catalog.category_ids if support[c]],
            "categories_without_ground_truth_support": [c for c in catalog.category_ids if not support[c]],
            "primary_category_accuracy": primary_correct / total if total else None,
            "primary_category_correct_count": primary_correct,
            "priority_accuracy": priority_correct / total if total else None,
            "priority_correct_count": priority_correct,
            "p1_recall": p1_scores["recall"] if p1_total else None,
            "p1_precision": p1_scores["precision"] if p1_tp + p1_fp else None,
            "p1_f1": p1_scores["f1"] if p1_total else None,
            "p1_tp": p1_tp, "p1_fp": p1_fp, "p1_fn": p1_fn, "p1_support": p1_total,
            "critical_under_prioritization_count": critical_under,
            "invalid_or_missing_p1_count": invalid_p1,
            "p1_raw_misses": raw_misses,
            "correctly_routed_fallback_p1_count": fallback_p1,
            "false_urgent_alert_rate": false_urgent / non_p1 if non_p1 else None,
            "false_urgent_alert_count": false_urgent,
            "priority_confusion": priority_matrix,
            "review_queue_rate": review_count / total if total else None,
            "review_queue_count": review_count,
            "business_action_three_state_accuracy": action_correct / total if total else None,
            "business_action_correct_count": action_correct,
            "business_action_confusion": action_matrix,
            "unsupported_reference_count": reference_unsupported,
            "reference_type_error_count": reference_type_errors,
            "reference_unknown_format_count": reference_unknown,
            "reference_ambiguous_count": reference_ambiguous,
            "reference_extraction_annotated_cases": reference_annotated_cases,
            "reference_extraction": _prf(reference_tp, reference_fp, reference_fn) if reference_annotated_cases else None,
            "warmup_client_seconds": [x.get("client_latency_seconds") for x in warmups],
            "confirmed_cold_loads": sum(x.get("load_confirmed_cold") is True for x in warmups),
            "warmup_load_seconds": [x.get("load_seconds") for x in warmups],
            "reload_observed_count": sum((x.get("load_seconds") or 0) >= 1 for x in timings),
            "retry_count": sum(x.get("retry_count", 0) or 0 for x in [*timings, *warmups]) + sum(x.get("retry_count", 0) or 0 for x in items) + source.get("warmup_retry_count", 0),
            "server_generation_seconds_total": sum(x.get("generation_seconds", 0) or 0 for x in timings),
            "measured_inference_count": len(timings),
            "context_uncertain_count": sum(x.get("context_preflight", {}).get("status") == "uncertain" for x in items),
            "context_overflow_count": sum(x.get("status") == "context_overflow" for x in items),
        }
    conditional["metadata"].update({k: run[k] for k in ("variant", "transport", "dataset_kind", "rule_config_hash", "rule_config_enabled", "historical_baseline") if k in run})
    conditional["recommended_for_further_evaluation"] = []
    conditional["limitations"].append("No automatic model recommendation; compare end-to-end urgent recall, coverage and failure modes before further evaluation.")
    return conditional


def _email_for_item(run: dict, item: dict) -> dict | None:
    # Historical smoke results identify cases, not embedded emails. Resolve only
    # the original immutable fixture; never expose test labels to prompts.
    from .config import Settings
    from .dataset import load_dataset
    if run.get("dataset_kind", "original") != "original":
        return None
    cases, digest = load_dataset(Settings().dataset, Catalog())
    if digest != run["dataset_hash"]:
        return None
    return next((x.email for x in cases if x.id == item["case_id"]), None)
