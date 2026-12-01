#!/usr/bin/env python3
"""Estimated cost vs worst-case reserved cost for each live stage of the Phase 4.5 plan (offline).

Usage (repository root):
    python -X utf8 benchmarks/tools/plan_stage_budgets.py           # print
    python -X utf8 benchmarks/tools/plan_stage_budgets.py --write   # also write benchmarks/reports/phase4_5_1/STAGED_BUDGET.{md,json}

- ESTIMATED cost: heuristic input tokens (system + schema + wrapped e-mail, same heuristic as the package),
  output tokens = heuristic size of the labelled expected JSON, thinking 100 (Flash-Lite minimal) or 400
  (Flash low), priced at each configuration's price_date. An estimate, not a measurement.
- WORST-CASE RESERVED cost: exactly what gemini/budget.py reserves: input upper bound (UTF-8 bytes of system
  + e-mail + 3 x schema + margin) at the highest input price of any period, plus max_output_tokens at the
  highest output price, for EVERY possible attempt (1 + max_retries). This is the minimum ceiling for which
  the whole plan can run without a budget refusal. Application-side figures, not Google's invoice.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks" / "src"))
sys.path.insert(0, str(ROOT / "tools"))
import build_studio_package as pkg  # noqa: E402
from mailflow_benchmark.gemini.budget import input_upper_bound, worst_case_cost_usd  # noqa: E402
from mailflow_benchmark.gemini.config import ExperimentConfig  # noqa: E402
from mailflow_benchmark.gemini.harness import VARIANTS_DIR, gate  # noqa: E402
from mailflow_benchmark.gemini.pricing import call_cost_usd  # noqa: E402

EXP = ROOT / "benchmarks/prompts/phase4_5/experiments"
OUT = ROOT / "benchmarks/reports/phase4_5_1"
THINKING_ESTIMATE = {"minimal": 100, "low": 400, "medium": 800, "high": 1500}


def _cases(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [{"case_id": c["case_id"], "input": c["input"], "expected": c["expected_output"]} for c in data["cases"]]


def stage_cost(configs: list[ExperimentConfig], cases: list[dict]) -> dict:
    template = (VARIANTS_DIR / "user_template.txt").read_text(encoding="utf-8").rstrip("\n")
    schema = (VARIANTS_DIR / "output_schema.gemini.json").read_text(encoding="utf-8")
    rows, total_est, total_worst, requests, max_attempts = [], 0.0, 0.0, 0, 0
    for c in configs:
        system = (VARIANTS_DIR / f"{c.prompt_variant}.system.md").read_text(encoding="utf-8")
        est = worst = 0.0
        sent = 0
        for case in cases:
            user, _, _ = gate(case["case_id"], case["input"], template)
            if user is None:
                continue
            sent += c.repeats
            tokens_in = pkg.estimate_tokens(system) + pkg.estimate_tokens(schema) + pkg.estimate_tokens(user)
            tokens_out = pkg.estimate_tokens(json.dumps(case["expected"], ensure_ascii=False))
            est += c.repeats * call_cost_usd(c.model, c.price_date, input_tokens=tokens_in, output_tokens=tokens_out,
                                             thought_tokens=THINKING_ESTIMATE[c.thinking_level])
            worst += c.repeats * (1 + c.max_retries) * worst_case_cost_usd(
                c.model, input_upper_bound(system=system, user=user, schema_json=schema), c.max_output_tokens)
        rows.append({"config": c.experiment_id, "model": c.model, "variant": c.prompt_variant,
                     "thinking": c.thinking_level, "requests": sent, "max_attempts_per_request": 1 + c.max_retries,
                     "estimated_usd": round(est, 4), "worst_case_reserved_usd": round(worst, 4)})
        total_est += est
        total_worst += worst
        requests += sent
        max_attempts += sent * (1 + c.max_retries)
    return {"configs": rows, "requests": requests, "max_billable_attempts": max_attempts,
            "estimated_usd": round(total_est, 4), "worst_case_reserved_usd": round(total_worst, 4)}


def build() -> dict:
    smoke = ExperimentConfig.from_file(EXP / "stage1_smoke.json")
    paired = ExperimentConfig.from_file(EXP / "stage2_paired.json")
    smoke_cases = _cases(ROOT / "benchmarks/data/phase4_5_1/smoke_case.json")
    eval2 = _cases(ROOT / "benchmarks/data/phase4_5_1/eval2_facts_dataset.json")
    # Stage 3 is conditional: illustrative sizing for ONE extra Flash-Lite arm per variant (no retries).
    base = paired[0]
    stage3 = {v: stage_cost([ExperimentConfig(**{**base.to_dict(), "experiment_id": f"S3-{v}", "prompt_variant": v,
                                                 "max_retries": 0, "escalation_triggers": ()})], eval2)
              for v in ("minimal", "complete")}
    return {
        "generated_by": "benchmarks/tools/plan_stage_budgets.py",
        "note": "Estimated = heuristic tokens x dated prices. Worst-case reserved = what gemini/budget.py reserves "
                "for every possible attempt (minimum ceiling to run the whole stage). Neither is Google's invoice.",
        "stage1_smoke": stage_cost(smoke, smoke_cases),
        "stage2_paired": stage_cost(paired, eval2),
        "stage3_conditional_examples": stage3,
        "stage4_escalation_simulation": {"requests": 0, "estimated_usd": 0.0, "worst_case_reserved_usd": 0.0,
                                         "note": "Computed offline from Stage 2 outputs; no new request."},
    }


def to_markdown(r: dict) -> str:
    lines = ["# Phase 4.5 staged budget — estimated vs worst-case reserved (generated)", "",
             f"Generated by `{r['generated_by']}`. {r['note']}", "",
             "| Stage | Config | Model | Variant | Requests | Max attempts each | Estimated USD | Worst-case reserved USD |",
             "|---|---|---|---|---|---|---|---|"]
    for name, key in (("1 smoke", "stage1_smoke"), ("2 paired", "stage2_paired")):
        for row in r[key]["configs"]:
            lines.append(f"| {name} | {row['config']} | `{row['model']}` | {row['variant']} | {row['requests']} | "
                         f"{row['max_attempts_per_request']} | {row['estimated_usd']:.4f} | {row['worst_case_reserved_usd']:.4f} |")
        lines.append(f"| **{name} total** | | | | **{r[key]['requests']}** | | **{r[key]['estimated_usd']:.4f}** | "
                     f"**{r[key]['worst_case_reserved_usd']:.4f}** |")
    for v, s in r["stage3_conditional_examples"].items():
        row = s["configs"][0]
        lines.append(f"| 3 (conditional, example) | {row['config']} | `{row['model']}` | {v} | {row['requests']} | 1 | "
                     f"{row['estimated_usd']:.4f} | {row['worst_case_reserved_usd']:.4f} |")
    lines.append("| 4 escalation simulation | — | — | — | 0 | — | 0 | 0 |")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    report = build()
    md = to_markdown(report)
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "STAGED_BUDGET.json").write_bytes((json.dumps(report, indent=2) + "\n").encode("utf-8"))
        (OUT / "STAGED_BUDGET.md").write_bytes(md.encode("utf-8"))
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
