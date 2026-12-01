"""Metrics for Gemini benchmark records (Phase 4.5 methodology; credit rule tightened in Stage 2).

Separate measures, never folded into one score: categories (per-category P/R/F1, micro, macro),
action required (tri-state exact match), urgency facts, evidence validity, human-review detection,
structured-output validity, held / failed / missing outputs, latency, tokens and estimated cost.
"End-to-end" figures count held, failed and missing outputs as wrong; "valid-only" figures use valid
outputs only. Email summaries are exported for human grading and are not scored automatically.
Priority is not measured: the model does not output one (facts-first, proposed design).
"""
from __future__ import annotations

from statistics import median

FACTS = ("deadline_today_or_past", "vehicle_immobilised", "escalation_or_complaint", "legal_or_judicial")
EVIDENCE_ERRORS = ("quote not found", "fact without valid evidence", "reference not in its declared source")


def _prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
    return p, r, f


def _percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))]


def credited(record: dict) -> dict:
    """The prediction that may earn credit: only a contract-VALID output. A contract violation, a failed call or an
    unexecuted case predicts nothing (it is scored as wrong end to end), whatever its individual fields say."""
    out = record.get("final_output")
    return out if record.get("final_status") == "valid" and isinstance(out, dict) else {}


def _str(value):
    return value if isinstance(value, str) else None


def _ids(output, field: str) -> set[str]:
    """Identifier set of a list field; anything malformed (null, missing, wrong type) is an empty prediction."""
    value = output.get(field) if isinstance(output, dict) else None
    return {x for x in value if isinstance(x, str)} if isinstance(value, list) else set()


def _fact(output, fact: str):
    facts = output.get("urgency_facts") if isinstance(output, dict) else None
    item = facts.get(fact) if isinstance(facts, dict) else None
    return item.get("value", "missing") if isinstance(item, dict) else "missing"


def compute(result: dict, cases: list[dict]) -> dict:
    """End-to-end measures over ALL records: only contract-valid outputs earn credit; contract violations, failed and
    unexecuted cases count as wrong (missed categories stay in the recall denominators). Valid-only figures are
    reported beside them with their explicit denominator. Malformed predictions never raise."""
    expected = {c["case_id"]: c["expected"] for c in cases}
    records = result["records"]
    statuses: dict[str, int] = {}
    for r in records:
        statuses[r["final_status"]] = statuses.get(r["final_status"], 0) + 1
    calls = [c for r in records for c in r["calls"]]
    valid = [r for r in records if r["final_status"] == "valid" and isinstance(r.get("final_output"), dict)]
    parsed = [r for r in records if r["final_status"] in ("valid", "contract_violation")
              and isinstance(r.get("final_output"), dict)]

    # categories (multi-label), end-to-end: an output without credit predicts nothing
    labels = sorted({c for e in expected.values() for c in e.get("category_ids", [])}
                    | {c for r in valid for c in _ids(credited(r), "category_ids")})
    counts = {lbl: [0, 0, 0] for lbl in labels}
    primary_hits = 0
    for r in records:
        exp = set(expected[r["case_id"]].get("category_ids", []))
        pred = _ids(credited(r), "category_ids")
        for lbl in labels:
            counts[lbl][0] += lbl in exp and lbl in pred
            counts[lbl][1] += lbl not in exp and lbl in pred
            counts[lbl][2] += lbl in exp and lbl not in pred
        if _str(credited(r).get("primary_category_id")) == expected[r["case_id"]].get("primary_category_id"):
            primary_hits += 1
    per_cat = {lbl: dict(zip(("precision", "recall", "f1"), _prf(*v)), support=v[0] + v[2]) for lbl, v in counts.items()}
    tp, fp, fn = (sum(v[i] for v in counts.values()) for i in range(3))
    supported = [v["f1"] for v in per_cat.values() if v["support"] and v["f1"] is not None]
    valid_primary = sum(_str(credited(r).get("primary_category_id")) == expected[r["case_id"]].get("primary_category_id")
                        for r in valid)

    def tri_state(field):
        rows = [(expected[r["case_id"]].get(field), credited(r).get(field, "missing") if credited(r) else "missing")
                for r in records if field in expected[r["case_id"]]]
        return {"n": len(rows), "end_to_end_accuracy": (sum(a == b for a, b in rows) / len(rows)) if rows else None}

    review = [(expected[r["case_id"]].get("requires_review"), credited(r).get("requires_review"))
              for r in records if "requires_review" in expected[r["case_id"]]]
    rp, rr, rf = _prf(sum(a is True and b is True for a, b in review), sum(a is False and b is True for a, b in review),
                      sum(a is True and b is not True for a, b in review))
    facts = {}
    for fact in FACTS:
        rows = [(expected[r["case_id"]]["urgency_facts"][fact]["value"], _fact(credited(r), fact))
                for r in records if "urgency_facts" in expected[r["case_id"]]]
        facts[fact] = {"n": len(rows), "end_to_end_accuracy": (sum(a == b for a, b in rows) / len(rows)) if rows else None}
    evidence_bad = sum(any(any(k in str(v) for k in EVIDENCE_ERRORS) for v in r["violations"]) for r in parsed)
    latencies = [c["latency_seconds"] for c in calls]
    tokens = {k: sum((c.get("usage") or {}).get(k, 0) for c in calls)
              for k in ("input_tokens", "output_tokens", "thought_tokens", "cached_tokens")}
    cost = sum(c["cost_usd_estimated"] or 0.0 for c in calls)
    charged = sum(c.get("budget_charged_usd") or 0.0 for c in calls)
    reserved = sum(c.get("budget_reserved_usd") or 0.0 for c in calls)
    attempted = [r for r in records if r["calls"]]
    return {
        "records": len(records), "status_counts": statuses,
        "credit_rule": "Only contract-valid outputs earn credit; contract violations, failures and unexecuted cases "
                       "are scored as wrong end to end (denominator = all records).",
        "structured_output_validity": (sum(c["status"] == "completed_json" for c in calls) / len(calls)) if calls else None,
        "contract_valid_rate": (sum(r["final_status"] == "valid" for r in attempted) / len(attempted)) if attempted else None,
        "categories": {"micro": dict(zip(("precision", "recall", "f1"), _prf(tp, fp, fn))),
                       "macro_f1": (sum(supported) / len(supported)) if supported else None,
                       "primary_accuracy_end_to_end": primary_hits / len(records) if records else None,
                       "primary_accuracy_valid_only": {"accuracy": valid_primary / len(valid) if valid else None,
                                                       "denominator": len(valid)},
                       "per_category": per_cat},
        "action_required": tri_state("business_action_required"),
        "urgency_facts": facts,
        "evidence_validity_rate": (1 - evidence_bad / len(parsed)) if parsed else None,
        "evidence_validity_denominator": len(parsed),
        "human_review_detection": {"precision": rp, "recall": rr, "f1": rf, "n": len(review)},
        "escalations": sum(any(c["escalated"] for c in r["calls"]) for r in records),
        "latency_seconds": {"p50": median(latencies) if latencies else None, "p95": _percentile(latencies, 0.95)},
        "tokens": tokens, "estimated_cost_usd": round(cost, 6),
        "calls_without_reliable_usage": sum(c["cost_usd_estimated"] is None for c in calls),
        "budget_reserved_usd": round(reserved, 6), "budget_charged_usd": round(charged, 6),
        "estimated_cost_per_email_usd": round(cost / len(attempted), 6) if attempted else None,
        "summaries_for_human_grading": [{"case_id": r["case_id"], "repeat": r["repeat"],
                                         "summary": _str(r["final_output"].get("email_summary_fr"))} for r in parsed],
        "cost_is_estimate": ("Estimated cost: reported usage x dated price table (calls without reliable usage "
                             "excluded and counted). Budget charged: application ledger (worst-case reservation "
                             "kept when usage is unreliable). Neither is Google's invoice."),
    }


# ---- Stage 2 additions (EVAL2 accuracy report) -------------------------------------------------------------
FOCUS_VIEWS = {  # employee focus views (proposed attachments, owner validation pending)
    "devis": ("category_ids", "CAT_DEVIS"),
    "arret_de_valeur": ("subcategory_ids", "SUB_ARRET_VALEURS"),
    "accord_irrevocable": ("subcategory_ids", "SUB_LETTRE_IRREVOCABLE_EPAVE"),
}
EXECUTED_STATUSES = ("valid", "contract_violation", "invalid_json", "truncated")


def _subset(result: dict, cases: list[dict], ids: set[str]) -> tuple[dict, list[dict]]:
    return ({**result, "records": [r for r in result["records"] if r["case_id"] in ids]},
            [c for c in cases if c["case_id"] in ids])


def _content_free(metrics: dict) -> dict:
    """Model-written summaries can echo e-mail text: withheld from Stage 2 reports (count kept)."""
    out = dict(metrics)
    out["summaries_withheld"] = len(out.pop("summaries_for_human_grading", []))
    return out


def stage2_report(result: dict, cases: list[dict], label_status: dict[str, str],
                  sensitivity_exclusions: tuple[str, ...] = ("EVAL2-14",)) -> dict:
    """``compute`` for all cases and for the unambiguous / provisional slices, plus subcategory accuracy,
    focus-view detection, execution accounting, latency mean and a content-free per-case table.
    Failed and unexecuted cases stay in every end-to-end denominator (counted as wrong)."""
    expected = {c["case_id"]: c["expected"] for c in cases}
    records = result["records"]
    statuses = [r["final_status"] for r in records]
    accounting = {
        "cases": len(records),
        "executed_with_model_output": sum(s in EXECUTED_STATUSES for s in statuses),
        "failed_execution": sum(bool(r["calls"]) and r["final_status"] not in EXECUTED_STATUSES for r in records),
        "unexecuted": sum(not r["calls"] for r in records),
        "requests_sent": sum(c["attempts"] for r in records for c in r["calls"]),
        "stop_reason": result.get("stop_reason"),
        "contract_valid_outputs": statuses.count("valid"),
        "contract_invalid_outputs": statuses.count("contract_violation"),
    }
    sub_exact = sum(bool(credited(r)) and _ids(credited(r), "subcategory_ids") == set(expected[r["case_id"]]["subcategory_ids"])
                    for r in records)
    tp = fp = fn = 0
    for r in records:
        exp, pred = set(expected[r["case_id"]]["subcategory_ids"]), _ids(credited(r), "subcategory_ids")
        tp, fp, fn = tp + len(exp & pred), fp + len(pred - exp), fn + len(exp - pred)
    views = {}
    for name, (field, label) in FOCUS_VIEWS.items():
        e = {r["case_id"] for r in records if label in expected[r["case_id"]][field]}
        p = {r["case_id"] for r in records if label in _ids(credited(r), field)}
        prec, rec, f1 = _prf(len(e & p), len(p - e), len(e - p))
        views[name] = {"support": len(e), "predicted": len(p), "precision": prec, "recall": rec, "f1": f1,
                       "false_negatives": sorted(e - p), "false_positives": sorted(p - e)}
    latencies = [c["latency_seconds"] for r in records for c in r["calls"]]
    table = []
    for r in records:
        e, o = expected[r["case_id"]], credited(r)
        raw = r.get("final_output") if isinstance(r.get("final_output"), dict) else {}
        call = r["calls"][0] if r["calls"] else {}
        raw_action = raw.get("business_action_required", "missing")
        table.append({
            "case_id": r["case_id"], "label_status": label_status.get(r["case_id"], "unknown"),
            "final_status": r["final_status"], "credited": bool(o), "http_status": call.get("http_status"),
            "expected_primary": e["primary_category_id"],
            "predicted_primary": _str(raw.get("primary_category_id")),  # as returned (diagnosis only)
            "primary_ok": _str(o.get("primary_category_id")) == e["primary_category_id"],  # credited outputs only
            "categories_exact": bool(o) and _ids(o, "category_ids") == set(e["category_ids"]),
            "subcategories_exact": bool(o) and _ids(o, "subcategory_ids") == set(e["subcategory_ids"]),
            "action_expected": e["business_action_required"],
            "action_predicted": raw_action if raw_action in (True, False, None) else "invalid",
            "action_ok": bool(o) and o.get("business_action_required") == e["business_action_required"],
            "review_expected": e["requires_review"],
            "review_predicted": raw.get("requires_review") if isinstance(raw.get("requires_review"), bool) else None,
            "violations": len(r["violations"]), "latency_seconds": call.get("latency_seconds"),
            "input_tokens": (call.get("usage") or {}).get("input_tokens"),
            "output_tokens": (call.get("usage") or {}).get("output_tokens"),
        })
    slices = {}
    for name in ("unambiguous", "provisional"):
        ids = {cid for cid, st in label_status.items() if st == name}
        sub_result, sub_cases = _subset(result, cases, ids)
        slices[name] = _content_free(compute(sub_result, sub_cases)) if sub_cases else None
    return {
        "provisional_notice": "Synthetic dataset (40 fictional cases), developer-authored labels, 13 provisional; "
                              "low support per category. Directional results only.",
        "accounting": accounting,
        "all_cases": _content_free(compute(result, cases)),
        "slices": slices,
        "subcategories": {"exact_set_accuracy_end_to_end": sub_exact / len(records) if records else None,
                          "micro": dict(zip(("precision", "recall", "f1"), _prf(tp, fp, fn)))},
        "focus_views": views,
        "sensitivity": {
            f"excluding_{'_'.join(sensitivity_exclusions)}": {
                scope: (_content_free(compute(*_subset(result, cases, ids - set(sensitivity_exclusions))))
                        if ids - set(sensitivity_exclusions) else None)
                for scope, ids in (("all_cases", {c["case_id"] for c in cases}),
                                   ("unambiguous", {k for k, v in label_status.items() if v == "unambiguous"}),
                                   ("provisional", {k for k, v in label_status.items() if v == "provisional"}))}},
        "contract_violations": {"cases": statuses.count("contract_violation"),
                                "total_violations": sum(len(r["violations"]) for r in records)},
        "latency_seconds": {"mean": sum(latencies) / len(latencies) if latencies else None,
                            "median": median(latencies) if latencies else None,
                            "p95": _percentile(latencies, 0.95)},
        "per_case": table,
    }
