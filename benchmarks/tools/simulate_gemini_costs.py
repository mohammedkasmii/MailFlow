"""Monthly cost simulation for direct Gemini (Phase 4.5 preparation). ESTIMATES ONLY — nothing measured.

Usage (repository root):  python -X utf8 benchmarks/tools/simulate_gemini_costs.py [--write]

Inputs: the dated price table (mailflow_benchmark.gemini.pricing, read 2026-12-01) and the heuristic
fixed-prompt sizes from benchmarks/prompts/phase4_5/MANIFEST.json. Every other number is an explicit
assumption in ASSUMPTIONS. Output is deterministic. With --write, results are saved to
benchmarks/reports/phase4_5_prep/COST_SIMULATION.json and .md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks" / "src"))
from mailflow_benchmark.gemini.pricing import IMPLICIT_CACHE_MIN_TOKENS, VERIFIED_ON, price_on  # noqa: E402

ASSUMPTIONS = {
    "price_date": "2027-01-01 (Flash prices double on that date; December 2026 Flash prices shown separately)",
    "days_per_month": 30,
    "email_payload_tokens": {"short": 250, "typical": 500, "long_thread": 1200},
    "output_tokens": 600,
    "thought_tokens": {"gemini-3.5-flash-lite@minimal": 100, "gemini-3.8-flash@low": 400},
    "schema_counts_as_input": True,
    "retry_and_invalid_overhead": 1.05,
    "escalation_rate": {"low": 0.10, "central": 0.15, "high": 0.30},
    "implicit_cache_hit_rate": {"none": 0.0, "plausible": 0.7},
    "implicit_cache_min_tokens": IMPLICIT_CACHE_MIN_TOKENS,
    "document_analysis": {"share_of_emails": 0.2, "pages_per_document": 3, "tokens_per_page": 560,
                          "document_prompt_tokens": 1500, "output_tokens": 400},
    "usd_to_mad": 9.855,
    "usd_to_mad_band": [9.362, 10.348],
    "usd_to_mad_source": "Bank Al-Maghrib indicative rate for 2 Oct 2026 as reported by Hespress (latest found on "
                         "2026-12-01); the dirham moves within a ±5% band; replace with the current BAM rate",
}
MODES = {
    "flash_lite_only": [("gemini-3.5-flash-lite", "minimal", 1.0)],
    "flash_only": [("gemini-3.8-flash", "low", 1.0)],
    "flash_lite_with_escalation": [("gemini-3.5-flash-lite", "minimal", 1.0), ("gemini-3.8-flash", "low", None)],
}


def per_email_cost(model, level, fixed, payload, hit_rate, price_date):
    p = price_on(model, price_date)
    cached = fixed * hit_rate if fixed >= IMPLICIT_CACHE_MIN_TOKENS else 0
    uncached = fixed + payload - cached
    thought = ASSUMPTIONS["thought_tokens"][f"{model}@{level}"]
    return (uncached * p.input + cached * p.cached_input + (ASSUMPTIONS["output_tokens"] + thought) * p.output) / 1e6


def simulate(price_date="2027-01-01"):
    manifest = json.loads((ROOT / "benchmarks/prompts/phase4_5/MANIFEST.json").read_text(encoding="utf-8"))
    rows = []
    payload = ASSUMPTIONS["email_payload_tokens"]["typical"]
    for variant, info in manifest["variants"].items():
        fixed = info["fixed_input_estimated_tokens"]
        for mode, steps in MODES.items():
            for cache_name, hit in ASSUMPTIONS["implicit_cache_hit_rate"].items():
                per_email = 0.0
                for model, level, share in steps:
                    share = ASSUMPTIONS["escalation_rate"]["central"] if share is None else share
                    per_email += share * per_email_cost(model, level, fixed, payload, hit, price_date)
                per_email *= ASSUMPTIONS["retry_and_invalid_overhead"]
                for volume in (50, 100, 200):
                    usd = per_email * volume * ASSUMPTIONS["days_per_month"]
                    rows.append({"variant": variant, "mode": mode, "cache": cache_name, "emails_per_day": volume,
                                 "fixed_input_tokens": fixed, "usd_per_email": round(per_email, 6),
                                 "usd_per_month": round(usd, 2), "mad_per_month": round(usd * ASSUMPTIONS["usd_to_mad"], 2)})
    doc = ASSUMPTIONS["document_analysis"]
    doc_rows = []
    for model, level in (("gemini-3.5-flash-lite", "minimal"), ("gemini-3.8-flash", "low")):
        p = price_on(model, price_date)
        tokens_in = doc["document_prompt_tokens"] + doc["pages_per_document"] * doc["tokens_per_page"]
        per_doc = (tokens_in * p.input + (doc["output_tokens"] + ASSUMPTIONS["thought_tokens"][f"{model}@{level}"]) * p.output) / 1e6
        for volume in (50, 100, 200):
            usd = per_doc * volume * doc["share_of_emails"] * ASSUMPTIONS["days_per_month"]
            doc_rows.append({"model": model, "emails_per_day": volume, "usd_per_document": round(per_doc, 6),
                             "usd_per_month": round(usd, 2), "mad_per_month": round(usd * ASSUMPTIONS["usd_to_mad"], 2)})
    explicit = []
    fixed = manifest["variants"]["compact"]["fixed_input_estimated_tokens"]
    for model in ("gemini-3.5-flash-lite", "gemini-3.8-flash"):
        p = price_on(model, price_date)
        storage = fixed / 1e6 * p.cache_storage_per_hour * 24 * ASSUMPTIONS["days_per_month"]
        for volume in (50, 100, 200):
            saving = volume * ASSUMPTIONS["days_per_month"] * fixed * (p.input - p.cached_input) / 1e6
            explicit.append({"model": model, "emails_per_day": volume, "saving_usd": round(saving, 2),
                             "storage_usd": round(storage, 2), "net_usd": round(saving - storage, 2)})
    return {"status": "ESTIMATE — no measured usage; replace assumptions with measured usage after an authorised run",
            "explicit_cache_rows": explicit,
            "prices_verified_on": VERIFIED_ON, "price_date": price_date, "assumptions": ASSUMPTIONS,
            "token_method": manifest["token_method"], "triage_rows": rows, "document_analysis_rows": doc_rows}


def markdown(sim_2027, sim_2026):
    def get(sim, variant, mode, cache, vol):
        return next(r for r in sim["triage_rows"] if (r["variant"], r["mode"], r["cache"], r["emails_per_day"]) == (variant, mode, cache, vol))
    lines = ["# Gemini cost simulation — ESTIMATES (not measured)", "",
             f"Prices verified {sim_2027['prices_verified_on']}; Flash prices from {sim_2027['price_date']} (doubled). "
             f"USD→MAD {ASSUMPTIONS['usd_to_mad']} (band {ASSUMPTIONS['usd_to_mad_band'][0]}–{ASSUMPTIONS['usd_to_mad_band'][1]}). "
             "Token sizes are heuristic estimates; output 600 tokens, payload 500 tokens per e-mail, 30 days/month, "
             "+5 % retries/invalid, escalation 15 % (central).", "",
             "## Compact prompt (preferred), monthly cost", "",
             "| Mode | Cache | 50/day USD (MAD) | 100/day USD (MAD) | 200/day USD (MAD) |", "|---|---|---|---|---|"]
    for mode in MODES:
        for cache in ASSUMPTIONS["implicit_cache_hit_rate"]:
            cells = [f"{get(sim_2027, 'compact', mode, cache, v)['usd_per_month']:.2f} ({get(sim_2027, 'compact', mode, cache, v)['mad_per_month']:.0f})"
                     for v in (50, 100, 200)]
            lines.append(f"| {mode} | {cache} | " + " | ".join(cells) + " |")
    lines += ["", "## Prompt variants, Flash-Lite only, 100 e-mails/day, no cache hit", "",
              "| Variant | Fixed input tokens (est.) | USD per e-mail | USD/month | MAD/month |", "|---|---|---|---|---|"]
    for variant in ("minimal", "compact", "complete"):
        r = get(sim_2027, variant, "flash_lite_only", "none", 100)
        lines.append(f"| {variant} | {r['fixed_input_tokens']} | {r['usd_per_email']:.5f} | {r['usd_per_month']:.2f} | {r['mad_per_month']:.0f} |")
    lines += ["", "## Flash at December 2026 prices (before the 1 January 2027 increase), compact, no cache", "",
              "| 50/day USD | 100/day USD | 200/day USD |", "|---|---|---|",
              "| " + " | ".join(f"{get(sim_2026, 'compact', 'flash_only', 'none', v)['usd_per_month']:.2f}" for v in (50, 100, 200)) + " |",
              "", "## Separate document analysis (20 % of e-mails, one 3-page PDF each)", "",
              "| Model | 50/day USD (MAD) | 100/day USD (MAD) | 200/day USD (MAD) |", "|---|---|---|---|"]
    for model in ("gemini-3.5-flash-lite", "gemini-3.8-flash"):
        cells = [next(r for r in sim_2027["document_analysis_rows"] if r["model"] == model and r["emails_per_day"] == v) for v in (50, 100, 200)]
        lines.append(f"| {model} | " + " | ".join(f"{c['usd_per_month']:.2f} ({c['mad_per_month']:.0f})" for c in cells) + " |")
    lines += ["", "## Explicit context caching break-even (compact prefix kept 24 h/day, 100 % hit while cached)", "",
              "| Model | Volume/day | Monthly saving USD | Monthly storage USD | Net USD |", "|---|---|---|---|---|"]
    for row in sim_2027["explicit_cache_rows"]:
        lines.append(f"| {row['model']} | {row['emails_per_day']} | {row['saving_usd']:.2f} | {row['storage_usd']:.2f} | {row['net_usd']:+.2f} |")
    lines += ["", "Explicit caching is only documented for the GenerateContent API (the Interactions API supports implicit "
              "caching only), so using it would change the adapter's endpoint; implicit caching has no storage fee but "
              "is best-effort. Neither has been measured.", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sim_2027, sim_2026 = simulate("2027-01-01"), simulate("2026-12-15")
    text = markdown(sim_2027, sim_2026)
    print(text)
    if args.write:
        out = ROOT / "benchmarks/reports/phase4_5_prep"
        out.mkdir(parents=True, exist_ok=True)
        (out / "COST_SIMULATION.json").write_bytes((json.dumps({"from_2027_01_01": sim_2027, "december_2026": sim_2026},
                                                               ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        (out / "COST_SIMULATION.md").write_bytes(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
