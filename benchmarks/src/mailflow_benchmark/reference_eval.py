"""Offline evaluation of candidate extraction on annotated development cases."""
from __future__ import annotations

import json
from pathlib import Path
from .catalog import Catalog
from .extraction import ReferenceExtractor
from .metrics import _prf
from .runner_v2 import _challenge


def evaluate_challenge_references(path: Path) -> dict:
    cases, dataset_hash = _challenge(path, Catalog())
    annotations = json.loads(path.read_text(encoding="utf-8")).get("reference_annotations", {})
    extractor = ReferenceExtractor()
    per_case = []
    totals = {"tp": 0, "fp": 0, "fn": 0}
    for case in cases:
        if case.id not in annotations:
            continue
        expected = {(x["kind"], x["value"].casefold(), x["source"]) for x in annotations[case.id]}
        predicted = {(x["kind"], x["value"].casefold(), x["source"]) for x in extractor.extract(case.email)}
        counts = {"tp": len(expected & predicted), "fp": len(predicted - expected), "fn": len(expected - predicted)}
        per_case.append({"case_id": case.id, **counts})
        for key in totals:
            totals[key] += counts[key]
    return {"dataset_hash": dataset_hash, "annotation_status": "synthetic_provisional",
            "annotated_case_count": len(per_case), "metrics": _prf(**totals), "per_case": per_case,
            "limitation": "Candidate pattern matches on two synthetic annotated cases; no production validation."}
