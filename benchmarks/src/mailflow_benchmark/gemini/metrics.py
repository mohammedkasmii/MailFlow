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


# ---- MailFlow V1 contract report (12-field model output + Python record) -------------------------------------
def v1_report(result: dict, cases: list[dict], records_v1: dict[str, dict], label_status: dict[str, str], *,
              fictional: bool = False) -> dict:
    """Official V1 measures: only contract-valid records earn credit (invalid, failed and unexecuted cases are wrong
    end to end). Hard violations and soft findings are reported separately as rule codes (no values). Summaries and
    quotes appear only when ``fictional`` (decision D8)."""
    from collections import Counter

    from ..v1_contract import expected_v1
    exp = {c["case_id"]: expected_v1(c["expected"]) for c in cases}
    records = result["records"]
    ids = [r["case_id"] for r in records]
    rec = {cid: records_v1[cid] for cid in ids}
    ok = {cid: rec[cid]["contract"]["valid"] for cid in ids}
    cls = {cid: (rec[cid]["classification"] or {}) if ok[cid] else {} for cid in ids}

    def as_set(value):
        return {x for x in value if isinstance(x, str)} if isinstance(value, list) else set()

    statuses = [r["final_status"] for r in records]
    calls = [c for r in records for c in r["calls"]]
    accounting = {
        "cases": len(records), "requests_sent": sum(c["attempts"] for c in calls),
        "contract_valid": sum(ok.values()), "contract_invalid": statuses.count("contract_violation"),
        "execution_failures": sum(bool(r["calls"]) and r["final_status"] not in ("valid", "contract_violation")
                                  for r in records),
        "unexecuted": sum(not r["calls"] for r in records), "stop_reason": result.get("stop_reason"),
        "provider_schema_rejections": sum(c.get("http_status") == 400 for c in calls),
    }
    hard_codes = Counter(code.split(":")[0] for cid in ids for code in rec[cid]["contract"]["hard_violations"])
    soft_codes = Counter(code.split(":")[0] for cid in ids for code in rec[cid]["contract"]["soft_findings"])

    primary_hits = sum(cls[c].get("primary_category_id") == exp[c]["primary_category_id"] for c in ids)
    labels = sorted({x for c in ids for x in exp[c]["category_ids"]}
                    | {x for c in ids for x in as_set(cls[c].get("category_ids"))})
    counts = {lbl: [0, 0, 0] for lbl in labels}
    for c in ids:
        e, p = set(exp[c]["category_ids"]), as_set(cls[c].get("category_ids"))
        for lbl in labels:
            counts[lbl][0] += lbl in e and lbl in p
            counts[lbl][1] += lbl not in e and lbl in p
            counts[lbl][2] += lbl in e and lbl not in p
    per_cat = {lbl: dict(zip(("precision", "recall", "f1"), _prf(*v)), support=v[0] + v[2]) for lbl, v in counts.items()}
    tp, fp, fn = (sum(v[i] for v in counts.values()) for i in range(3))
    supported = [v["f1"] for v in per_cat.values() if v["support"] and v["f1"] is not None]
    # Corrected macro: every label expected OR predicted counts; an undefined F1 (no true positive) scores 0, so a
    # category predicted only as false positives lowers the average instead of being silently dropped.
    macro_all = [v["f1"] if v["f1"] is not None else 0.0 for v in per_cat.values()]
    stp = sfp = sfn = 0
    for c in ids:
        e, p = set(exp[c]["subcategory_ids"]), as_set(cls[c].get("subcategory_ids"))
        stp, sfp, sfn = stp + len(e & p), sfp + len(p - e), sfn + len(e - p)

    views = {}
    for name, field, label in (("devis", "category_ids", "CAT_DEVIS"),
                               ("arret_de_valeur", "subcategory_ids", "SUB_ARRET_VALEURS"),
                               ("accord_irrevocable", "subcategory_ids", "SUB_LETTRE_IRREVOCABLE_EPAVE")):
        e = {c for c in ids if label in exp[c][field]}
        p = {c for c in ids if label in as_set(cls[c].get(field))}
        pr, rc, f1 = _prf(len(e & p), len(p - e), len(e - p))
        views[name] = {"support": len(e), "precision": pr, "recall": rc, "f1": f1,
                       "false_negatives": sorted(e - p), "false_positives": sorted(p - e)}

    def accuracy(pairs):
        return {"n": len(pairs), "end_to_end_accuracy": sum(a == b for a, b in pairs) / len(pairs) if pairs else None}

    facts = {}
    for fact in ("deadline_today_or_past", "vehicle_immobilised", "complaint_or_escalation", "is_reminder"):
        pred = {c: rec[c]["facts"][fact]["predicted"] if ok[c] else "invalid" for c in ids}
        pairs = [(exp[c][fact], pred[c]) for c in ids]
        ttp = sum(e is True and p is True for e, p in pairs)
        tfp = sum(e is not True and p is True for e, p in pairs)
        tfn = sum(e is True and p is not True for e, p in pairs)
        tpr, trc, tf1 = _prf(ttp, tfp, tfn)
        facts[fact] = {**accuracy(pairs),
                       "exact_match_note": "official measure: null (unknown) is never counted as false",
                       "true_detection": {"true_positive": ttp, "false_positive": tfp, "false_negative": tfn,
                                          "precision": tpr, "recall": trc, "f1": tf1},
                       "predicted_values": {name: sum(p is value for _, p in pairs) if value != "invalid"
                                            else sum(p == "invalid" for _, p in pairs)
                                            for name, value in (("true", True), ("false", False), ("null", None),
                                                                ("invalid", "invalid"))},
                       "expected_false_predicted_null": sum(e is False and p is None for e, p in pairs),
                       "expected_true_predicted_null": sum(e is True and p is None for e, p in pairs),
                       "predicted_true_unverified": sum(ok[c] and rec[c]["facts"][fact]["predicted"] is True
                                                        and rec[c]["facts"][fact]["confirmed"] is not True for c in ids)}
    review_pairs = [(exp[c]["review_required"], rec[c]["review"]["required"]) for c in ids]
    rp, rr, rf = _prf(sum(a and b for a, b in review_pairs), sum((not a) and b for a, b in review_pairs),
                      sum(a and not b for a, b in review_pairs))
    doc_pairs = [(exp[c]["document_analysis_needed"] is True, rec[c]["document_analysis"]["needed"] is True) for c in ids]
    dp, dr, df = _prf(sum(a and b for a, b in doc_pairs), sum((not a) and b for a, b in doc_pairs),
                      sum(a and not b for a, b in doc_pairs))

    def expected_p1(c):
        e = exp[c]
        return ((e["action_required"] is True and (e["deadline_today_or_past"] is True or e["vehicle_immobilised"] is True))
                or e["complaint_or_escalation"] is True)

    def p1_basis_supported(c):
        """The ACTUAL basis used for P1: every cited fact must be confirmed with explicit support."""
        facts_used = [b.split(":", 1)[1] for b in rec[c]["priority"]["basis"] if b.startswith("supported:")]
        return bool(facts_used) and all(rec[c]["facts"][f]["support"] == "supported"
                                        and rec[c]["facts"][f]["confirmed"] is True for f in facts_used)

    unsupported_p1 = sorted(c for c in ids if rec[c]["priority"]["level"] == "P1"
                            and not (p1_basis_supported(c) and expected_p1(c)))
    important = {c for c in ids if exp[c]["action_required"] is True
                 and ({"CAT_DEVIS"} & set(exp[c]["category_ids"])
                      or {"SUB_ARRET_VALEURS", "SUB_LETTRE_IRREVOCABLE_EPAVE"} & set(exp[c]["subcategory_ids"])
                      or expected_p1(c))}
    # offline evaluation only: expected labels are never given to the model or the production classifier
    focus_fn = {c for v in views.values() for c in v["false_negatives"]}
    unflagged_misses = sorted(c for c in important if not rec[c]["review"]["required"]
                              and (cls[c].get("action_required") is False or rec[c]["priority"]["level"] in (None, "P4")
                                   or c in focus_fn))
    latencies = [c["latency_seconds"] for c in calls]
    table = []
    for r in records:
        c, rv = r["case_id"], rec[r["case_id"]]
        call = r["calls"][0] if r["calls"] else {}
        row = {"case_id": c, "label_status": label_status.get(c, "unknown"), "final_status": r["final_status"],
               "contract_valid": ok[c], "hard": rv["contract"]["hard_violations"], "soft": rv["contract"]["soft_findings"],
               "expected_primary": exp[c]["primary_category_id"], "predicted_primary": cls[c].get("primary_category_id"),
               "primary_ok": cls[c].get("primary_category_id") == exp[c]["primary_category_id"],
               "categories_exact": ok[c] and as_set(cls[c].get("category_ids")) == set(exp[c]["category_ids"]),
               "subcategories_exact": ok[c] and as_set(cls[c].get("subcategory_ids")) == set(exp[c]["subcategory_ids"]),
               "action_expected": exp[c]["action_required"], "action_predicted": cls[c].get("action_required", "invalid"),
               "review_expected": exp[c]["review_required"], "review_required": rv["review"]["required"],
               "review_reasons": rv["review"]["reasons"],
               "document_analysis_expected": exp[c]["document_analysis_needed"],
               "document_analysis_needed": rv["document_analysis"]["needed"],
               "document_status": rv["document_analysis"]["status"],
               "attachments": [{"candidate": i["document_type_candidate"], "basis": i["candidate_basis"]}
                               for i in rv["attachments"]["items"]],
               "priority": rv["priority"]["level"], "priority_basis": rv["priority"]["basis"],
               "escalation_withheld_unverified": rv["priority"]["escalation_withheld_unverified"],
               "facts": {f: {"expected": exp[c][f], "predicted": rv["facts"][f]["predicted"] if ok[c] else "invalid",
                             "confirmed": rv["facts"][f]["confirmed"], "support": rv["facts"][f].get("support")}
                         for f in ("deadline_today_or_past", "vehicle_immobilised", "complaint_or_escalation",
                                   "is_reminder")},
               "latency_seconds": call.get("latency_seconds"),
               "input_tokens": (call.get("usage") or {}).get("input_tokens"),
               "output_tokens": (call.get("usage") or {}).get("output_tokens")}
        if fictional:
            row["summary_fr"] = rv.get("summary_fr")
            row["evidence"] = [{k: e.get(k) for k in ("id", "field", "source", "verified", "quote")} for e in rv["evidence"]]
        table.append(row)
    n = len(ids)
    slices = {}
    for name in ("unambiguous", "provisional"):
        sub = [c for c in ids if label_status.get(c) == name]
        slices[name] = {"cases": len(sub), "contract_valid": sum(ok[c] for c in sub),
                        "primary_correct": sum(cls[c].get("primary_category_id") == exp[c]["primary_category_id"]
                                               for c in sub)}
    need = (7 * n + 7) // 8  # ceil(87.5% of the cases): 7 of 8, 35 of 40
    gates = {
        f"contract_valid_at_least_{need}_of_{n}": accounting["contract_valid"] >= need,
        "zero_provider_schema_rejections": accounting["provider_schema_rejections"] == 0,
        f"primary_correct_at_least_{need}_of_{n}": primary_hits >= need,
        "no_unflagged_important_misses": not unflagged_misses,
        "no_unsupported_urgency_escalation": not unsupported_p1,
        "complete_report": True,
    }
    return {
        "contract": "mailflow-v1 (12 model fields + Python record)",
        "provisional_notice": "Development regression cases (previously executed), synthetic data, provisional labels, "
                              "provisional priority policy. Not production acceptance.",
        "accounting": accounting,
        "hard_violations_by_rule": dict(sorted(hard_codes.items())),
        "soft_findings_by_rule": dict(sorted(soft_codes.items())),
        "categories": {"primary_accuracy_end_to_end": primary_hits / n if n else None, "primary_correct": primary_hits,
                       "primary_accuracy_valid_only": {"accuracy": (primary_hits / accounting["contract_valid"])
                                                       if accounting["contract_valid"] else None,
                                                       "denominator": accounting["contract_valid"]},
                       "micro": dict(zip(("precision", "recall", "f1"), _prf(tp, fp, fn))),
                       "macro_f1": sum(macro_all) / len(macro_all) if macro_all else None,
                       "macro_f1_labels": "expected or predicted (predicted-only labels score 0)",
                       "macro_f1_expected_labels_only": sum(supported) / len(supported) if supported else None,
                       "per_category": per_cat},
        "subcategories": {"micro": dict(zip(("precision", "recall", "f1"), _prf(stp, sfp, sfn)))},
        "focus_views": views,
        "action_required": accuracy([(exp[c]["action_required"], cls[c].get("action_required", "invalid")) for c in ids]),
        "facts": facts,
        "human_review": {"precision": rp, "recall": rr, "f1": rf, "n": n,
                         "note": "Expected = canonical review reasons minus document/authentication reasons (partly comparable)"},
        "document_analysis_needed": {"precision": dp, "recall": dr, "f1": df, "policy": "PROVISIONAL (D5)"},
        "priority_distribution": dict(Counter(str(rec[c]["priority"]["level"]) for c in ids)),
        "unsupported_urgency_escalations": unsupported_p1,
        "unflagged_important_misses": unflagged_misses,
        "summaries_present": sum(rec[c]["summary_present"] for c in ids),
        "latency_seconds": {"mean": sum(latencies) / len(latencies) if latencies else None,
                            "median": median(latencies) if latencies else None, "p95": _percentile(latencies, 0.95)},
        "tokens": {k: sum((c.get("usage") or {}).get(k, 0) for c in calls)
                   for k in ("input_tokens", "output_tokens", "thought_tokens", "cached_tokens")},
        "estimated_cost_usd": round(sum(c["cost_usd_estimated"] or 0.0 for c in calls), 8),
        "slices": slices, "pilot_gates": gates, "pilot_gates_passed": all(gates.values()),
        "per_case": table,
        "comparability_with_stage2_55_field_run": {
            "directly_comparable": ["primary accuracy", "category P/R/F1", "Devis (category level)",
                                    "Arrêt de valeur / Accord irrévocable (subcategory level)", "action required",
                                    "deadline today / vehicle immobilised / complaint-escalation facts"],
            "partly_comparable": ["human review (document reasons now separate)", "document analysis (Python policy)"],
            "not_comparable": ["contract validity", "evidence validity", "summary quality (no Stage 2 baseline saved)"],
        },
    }
