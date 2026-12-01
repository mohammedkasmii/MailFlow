"""Metrics for Gemini benchmark records (Phase 4.5 methodology).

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


def compute(result: dict, cases: list[dict]) -> dict:
    expected = {c["case_id"]: c["expected"] for c in cases}
    records = result["records"]
    statuses: dict[str, int] = {}
    for r in records:
        statuses[r["final_status"]] = statuses.get(r["final_status"], 0) + 1
    calls = [c for r in records for c in r["calls"]]
    valid = [r for r in records if r["final_status"] in ("valid", "contract_violation") and r["final_output"]]

    # categories (multi-label), end-to-end: a missing output predicts nothing
    labels = sorted({c for e in expected.values() for c in e.get("category_ids", [])}
                    | {c for r in valid for c in r["final_output"].get("category_ids", [])})
    counts = {lbl: [0, 0, 0] for lbl in labels}
    primary_hits = 0
    for r in records:
        exp = set(expected[r["case_id"]].get("category_ids", []))
        pred = set(r["final_output"].get("category_ids", [])) if r["final_output"] else set()
        for lbl in labels:
            counts[lbl][0] += lbl in exp and lbl in pred
            counts[lbl][1] += lbl not in exp and lbl in pred
            counts[lbl][2] += lbl in exp and lbl not in pred
        if r["final_output"] and r["final_output"].get("primary_category_id") == expected[r["case_id"]].get("primary_category_id"):
            primary_hits += 1
    per_cat = {lbl: dict(zip(("precision", "recall", "f1"), _prf(*v)), support=v[0] + v[2]) for lbl, v in counts.items()}
    tp, fp, fn = (sum(v[i] for v in counts.values()) for i in range(3))
    supported = [v["f1"] for v in per_cat.values() if v["support"] and v["f1"] is not None]

    def tri_state(field):
        rows = [(expected[r["case_id"]].get(field), r["final_output"].get(field) if r["final_output"] else "missing")
                for r in records if field in expected[r["case_id"]]]
        return {"n": len(rows), "end_to_end_accuracy": (sum(a == b for a, b in rows) / len(rows)) if rows else None}

    review = [(expected[r["case_id"]].get("requires_review"), (r["final_output"] or {}).get("requires_review"))
              for r in records if "requires_review" in expected[r["case_id"]]]
    rp, rr, rf = _prf(sum(a is True and b is True for a, b in review), sum(a is False and b is True for a, b in review),
                      sum(a is True and b is not True for a, b in review))
    facts = {}
    for fact in FACTS:
        rows = [(expected[r["case_id"]]["urgency_facts"][fact]["value"],
                 r["final_output"]["urgency_facts"][fact]["value"] if r["final_output"] else "missing")
                for r in records if "urgency_facts" in expected[r["case_id"]]]
        facts[fact] = {"n": len(rows), "end_to_end_accuracy": (sum(a == b for a, b in rows) / len(rows)) if rows else None}
    evidence_bad = sum(any(any(k in v for k in EVIDENCE_ERRORS) for v in r["violations"]) for r in valid)
    latencies = [c["latency_seconds"] for c in calls]
    tokens = {k: sum(c["usage"].get(k, 0) for c in calls) for k in ("input_tokens", "output_tokens", "thought_tokens", "cached_tokens")}
    cost = sum(c["cost_usd_estimated"] or 0.0 for c in calls)
    charged = sum(c.get("budget_charged_usd") or 0.0 for c in calls)
    reserved = sum(c.get("budget_reserved_usd") or 0.0 for c in calls)
    attempted = [r for r in records if r["calls"]]
    return {
        "records": len(records), "status_counts": statuses,
        "structured_output_validity": (sum(c["status"] == "completed_json" for c in calls) / len(calls)) if calls else None,
        "contract_valid_rate": (sum(r["final_status"] == "valid" for r in attempted) / len(attempted)) if attempted else None,
        "categories": {"micro": dict(zip(("precision", "recall", "f1"), _prf(tp, fp, fn))),
                       "macro_f1": (sum(supported) / len(supported)) if supported else None,
                       "primary_accuracy_end_to_end": primary_hits / len(records) if records else None,
                       "per_category": per_cat},
        "action_required": tri_state("business_action_required"),
        "urgency_facts": facts,
        "evidence_validity_rate": (1 - evidence_bad / len(valid)) if valid else None,
        "human_review_detection": {"precision": rp, "recall": rr, "f1": rf, "n": len(review)},
        "escalations": sum(any(c["escalated"] for c in r["calls"]) for r in records),
        "latency_seconds": {"p50": median(latencies) if latencies else None, "p95": _percentile(latencies, 0.95)},
        "tokens": tokens, "estimated_cost_usd": round(cost, 6),
        "calls_without_reliable_usage": sum(c["cost_usd_estimated"] is None for c in calls),
        "budget_reserved_usd": round(reserved, 6), "budget_charged_usd": round(charged, 6),
        "estimated_cost_per_email_usd": round(cost / len(attempted), 6) if attempted else None,
        "summaries_for_human_grading": [{"case_id": r["case_id"], "repeat": r["repeat"],
                                         "summary": r["final_output"].get("email_summary_fr")} for r in valid],
        "cost_is_estimate": ("Estimated cost: reported usage x dated price table (calls without reliable usage "
                             "excluded and counted). Budget charged: application ledger (worst-case reservation "
                             "kept when usage is unreliable). Neither is Google's invoice."),
    }
