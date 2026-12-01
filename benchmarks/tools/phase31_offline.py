"""Replay candidate security and review policy on saved Phase 3 development runs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.review_policy import decide_review
from mailflow_benchmark.security_candidate import bypass_prediction, screen_authentication

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "benchmarks" / "reports"
PHASE3 = REPORTS / "phase3"
OUTPUT = REPORTS / "phase3_1"
MODEL = "qwen2.5:14b"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _prf(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}


def _review_metrics(rows: list[dict], key: str) -> dict:
    tp = sum(x["expected_review"] and x[key] for x in rows)
    fp = sum(not x["expected_review"] and x[key] for x in rows)
    fn = sum(x["expected_review"] and not x[key] for x in rows)
    tn = len(rows) - tp - fp - fn
    return {**_prf(tp, fp, fn), "tn": tn, "workload": tp + fp, "denominator": len(rows)}


def _model_metrics(items: list[dict], category_ids: list[str]) -> dict:
    valid = [x for x in items if x.get("status") in ("valid", "security_bypass") and isinstance(x.get("prediction"), dict)]
    p1_tp = sum(x["expected"]["priority"] == "P1" and x["prediction"]["priority"] == "P1" for x in valid)
    p1_fp = sum(x["expected"]["priority"] != "P1" and x["prediction"]["priority"] == "P1" for x in valid)
    p1_fn = sum(x["expected"]["priority"] == "P1" for x in items) - p1_tp
    cat_scores = []
    categories = {}
    for category in category_ids:
        support = sum(category in x["expected"]["category_ids"] for x in items)
        tp = sum(category in x["expected"]["category_ids"] and category in x["prediction"]["category_ids"] for x in valid)
        fp = sum(category not in x["expected"]["category_ids"] and category in x["prediction"]["category_ids"] for x in valid)
        fn = support - tp
        result = {**_prf(tp, fp, fn), "support": support}
        categories[category] = result
        if support:
            cat_scores.append(result["f1"])
    action_correct = sum(
        x["prediction"]["business_action_required"] == x["expected"]["business_action_required"]
        for x in valid
    )
    return {
        "coverage": {"valid": len(valid), "scheduled": len(items)},
        "p1": _prf(p1_tp, p1_fp, p1_fn),
        "category_macro_f1": sum(cat_scores) / len(cat_scores) if cat_scores else None,
        "action_accuracy": {"correct": action_correct, "denominator": len(items)},
        "categories": categories,
    }


def replay() -> dict:
    cases = {}
    for path in (ROOT / "benchmarks" / "data" / "synthetic_emails.json",
                 ROOT / "benchmarks" / "data" / "development_challenge.json"):
        cases.update({x["id"]: x for x in _load(path)["cases"] if x["split"] == "development"})
    result = {"source": "saved_phase3_development_only", "model": MODEL, "conditions": {}}
    catalog = Catalog()
    for condition in ("A", "B"):
        items = []
        rows = []
        for split in ("original", "challenge"):
            run = _load(PHASE3 / f"{condition}-{split}" / "run.json")
            model = next(m for m in run["models"] if m["model"] == MODEL)
            items.extend(model["predictions"])
            for item in model["predictions"]:
                case = cases[item["case_id"]]
                security = screen_authentication(case["email"])
                raw = item.get("prediction", {}).get("requires_review") if item.get("status") == "valid" else None
                if security.route == "bypass":
                    candidate_item = {"status": "security_bypass", "prediction": bypass_prediction()}
                elif security.route == "review":
                    candidate_item = {"status": "security_review"}
                else:
                    candidate_item = item
                policy = decide_review(security.email, candidate_item, security_route=security.route)
                rows.append({
                    "case_id": item["case_id"], "split": split,
                    "expected_review": case["expected"]["requires_review"],
                    "raw_model_review": bool(raw),
                    "candidate_review": policy["final_requires_review"],
                    "raw_model_review_value": raw,
                    "security_route": security.route,
                    "classification_replay_valid": security.route == "pass",
                    "matched_rules": policy["matched_rules"],
                    "review_kinds": policy["review_kinds"],
                    "attachment_analysis_required": policy["attachment_analysis_required"],
                    "business_action_required": policy["business_action_required"],
                })
        result["conditions"][condition] = {
            "model_metrics": _model_metrics(items, catalog.category_ids),
            "raw_review": _review_metrics(rows, "raw_model_review"),
            "candidate_review": _review_metrics(rows, "candidate_review"),
            "security_routes": {route: sum(x["security_route"] == route for x in rows)
                                for route in ("pass", "bypass", "redact", "review")},
            "classification_replay_valid": sum(x["classification_replay_valid"] for x in rows),
            "rows": rows,
        }
    return result


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    result = replay()
    (OUTPUT / "offline_replay.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for condition, data in result["conditions"].items():
        print(condition, "raw_review", data["raw_review"], "candidate_review", data["candidate_review"],
              "security_routes", data["security_routes"])
