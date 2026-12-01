#!/usr/bin/env python3
"""Stage 2: 40-case EVAL2 classification accuracy run with gemini-3.5-flash-lite (thin pinned runner).

Usage (repository root):
    python -X utf8 benchmarks/tools/run_gemini_eval2.py --mock [--write]   # offline, mocked HTTP
    python -X utf8 benchmarks/tools/run_gemini_eval2.py --live --authorization AUTH.json \\
        --ledger DURABLE_DIR/eval2_ledger.jsonl --confirm "RUN P45-STAGE2-EVAL2-LITE: 40 REQUESTS TO gemini-3.5-flash-lite"

Reuses the reviewed components unchanged: canonical dataset verification, screening, the adapter (internal
reservation, store false, zero retries), the shared budget and ledger, authorise_live (attempt cap), the lightweight
provider schema, canonical local validation, and the smoke tool's preflight helpers. Adds only what a 40-case run
needs: the sanitised prompt (owner decision D1), local fictional -> canonical id mapping, sequential pacing and the
Stage 2 stop policy (HTTP 400/401/403/429, three consecutive execution failures, budget). Wrong predictions never
stop the run. Spending figures are application-side safeguards, not a provider invoice cap.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks" / "src"))
sys.path.insert(0, str(ROOT / "benchmarks" / "tools"))
sys.path.insert(0, str(ROOT / "tools"))
import build_eval2_sanitized_prompt as sanitized  # noqa: E402
import run_gemini_smoke as smoke  # noqa: E402
from mailflow_benchmark import synthetic_boundary  # noqa: E402
from mailflow_benchmark.gemini.adapter import GeminiInteractionsClient, build_request  # noqa: E402
from mailflow_benchmark.gemini.budget import (ExperimentBudget, LiveAuthorization, input_upper_bound,  # noqa: E402
                                              worst_case_cost_usd)
from mailflow_benchmark.gemini.config import ExperimentConfig  # noqa: E402
from mailflow_benchmark.gemini.execution import authorise_live, verify_dataset  # noqa: E402
from mailflow_benchmark.gemini.harness import LIGHT_SCHEMA_FILE, gate, run_benchmark  # noqa: E402
from mailflow_benchmark.gemini.metrics import stage2_report  # noqa: E402
from mailflow_benchmark.synthetic_boundary import SyntheticRegistry  # noqa: E402

PLAN = ROOT / "benchmarks/prompts/phase4_5/experiments/stage2_eval2_flash_lite.json"
EXPERIMENT_ID = "P45-STAGE2-EVAL2-LITE"
MODE = "stage2_eval2_flash_lite"
CONFIRMATION = "RUN P45-STAGE2-EVAL2-LITE: 40 REQUESTS TO gemini-3.5-flash-lite"
MODEL = "gemini-3.5-flash-lite"
DATASET = ROOT / "benchmarks/data/phase4_5_1/eval2_facts_dataset.json"
DATASET_SHA256 = "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d"
PROMPT_DIR = ROOT / "benchmarks/prompts/eval2_sanitized"
SYSTEM_FILE = "compact_sanitized.system.md"
PINNED_FILES = {
    SYSTEM_FILE: "e742af493f434a0b7ffaa0e1c1dfc1ca60d8c094f6f392a0a41fae4d06beb10e",
    LIGHT_SCHEMA_FILE: "cc5f64fc2fff1ad906813b02a198cf8a126fcf86d4e98611c75eb27b21d1ef22",
    "user_template.txt": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
    "id_mapping.json": "a9fa69ad5ce42b06eb2b6a07a1e2f33e139d1f41815db6e9949eb52f3b35ea05",
}
MAX_REQUESTS = 40
CEILING_USD = 1.10
# Pacing: target 12 RPM (limit 15) and <= 80 % of 250,000 TPM using a deliberately conservative token estimate
# (2 bytes per token for system + input + schema; the live smoke showed ~2.8 bytes per token without the schema).
TARGET_RPM, TPM_LIMIT, TPM_SAFETY = 12, 250_000, 0.8
MIN_INTERVAL_SECONDS = 5.1
PINNED_CONFIG = {"experiment_id": "S2-LITE", "model": MODEL, "prompt_variant": "compact_sanitized",
                 "thinking_level": "minimal", "max_output_tokens": 4096, "timeout_seconds": 60, "max_retries": 0,
                 "backoff_seconds": 0.0, "repeats": 1, "escalation_model": None, "escalation_thinking_level": None,
                 "escalation_triggers": [], "price_date": "2027-01-01"}
BINDING = {
    "mode": MODE, "model": MODEL, "max_requests": MAX_REQUESTS, "max_output_tokens": 4096,
    "dataset_sha256": DATASET_SHA256, "system_sha256": PINNED_FILES[SYSTEM_FILE],
    "schema_file": LIGHT_SCHEMA_FILE, "schema_sha256": PINNED_FILES[LIGHT_SCHEMA_FILE],
    "user_template_sha256": PINNED_FILES["user_template.txt"], "id_mapping_sha256": PINNED_FILES["id_mapping.json"],
    "min_interval_seconds": MIN_INTERVAL_SECONDS, "ceiling_usd": CEILING_USD,
}
MOCK_REPORT_DIR = ROOT / "benchmarks/reports/stage2_eval2_mock"


class Eval2Refused(RuntimeError):
    """The Stage 2 runner refused to start (content-free message)."""


def load_plan() -> tuple[dict, ExperimentConfig]:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    configs = ExperimentConfig.from_file(PLAN)
    if [c.to_dict() for c in configs] != [PINNED_CONFIG]:
        raise Eval2Refused("Stage 2 plan configuration differs from the reviewed configuration")
    if (plan.get("experiment_id") != EXPERIMENT_ID or plan.get("mode") != MODE
            or plan.get("reservation_ceiling_usd") != CEILING_USD or plan.get("max_http_attempts") != MAX_REQUESTS
            or plan.get("pacing", {}).get("min_interval_seconds") != MIN_INTERVAL_SECONDS):
        raise Eval2Refused("Stage 2 plan identity, ceiling, attempt cap or pacing differs from the reviewed values")
    return plan, configs[0]


def prepared_requests(dataset, config: ExperimentConfig) -> list[dict]:
    """The exact bodies the client would send, per case (held cases have none)."""
    system = (PROMPT_DIR / SYSTEM_FILE).read_text(encoding="utf-8")
    schema_text = (PROMPT_DIR / LIGHT_SCHEMA_FILE).read_text(encoding="utf-8")
    template = (PROMPT_DIR / "user_template.txt").read_text(encoding="utf-8").rstrip("\n")
    out = []
    for case in dataset.cases():
        user, _, _ = gate(case["case_id"], case["input"], template)
        if user is None:
            continue
        out.append({"case_id": case["case_id"],
                    "body": build_request(config.model, system, user, json.loads(schema_text), config.thinking_level,
                                          config.max_output_tokens),
                    "input_upper_bound": input_upper_bound(system=system, user=user, schema_json=schema_text),
                    "conservative_tokens": math.ceil(len((system + user + schema_text).encode("utf-8")) / 2)})
    return out


def pacing_and_budget(requests: list[dict]) -> dict:
    worst = [worst_case_cost_usd(MODEL, r["input_upper_bound"], 4096) for r in requests]
    tpm_interval = 60 * max(r["conservative_tokens"] for r in requests) / (TPM_SAFETY * TPM_LIMIT)
    required = max(60 / TARGET_RPM, tpm_interval)
    return {"requests": len(requests), "worst_case_total_usd": round(sum(worst), 7),
            "worst_case_max_per_request_usd": round(max(worst), 7), "required_min_interval_seconds": round(required, 3),
            "effective_rpm": round(60 / MIN_INTERVAL_SECONDS, 2),
            "conservative_tpm": round(max(r["conservative_tokens"] for r in requests) * 60 / MIN_INTERVAL_SECONDS)}


def payload_findings(body: dict) -> list[str]:
    found = sanitized.scan({"system": body["system_instruction"], "input": body["input"],
                            "schema": json.dumps(body["response_format"]["schema"], ensure_ascii=False)})
    return sorted({x for v in found.values() for x in v})


def preflight(authorization_path: Path, ledger_path: Path, confirmation: str):
    if confirmation != CONFIRMATION:
        raise Eval2Refused("Operator confirmation phrase is missing or different")
    _, config = load_plan()
    if smoke.request_policy_violations([config]):
        raise Eval2Refused("Request policy differs from the reviewed policy")
    for name, digest in PINNED_FILES.items():
        if smoke._sha(PROMPT_DIR / name) != digest:
            raise Eval2Refused("Sanitised prompt, schema, template or id mapping differs from the reviewed files")
    if smoke._sha(DATASET) != DATASET_SHA256:
        raise Eval2Refused("EVAL2 dataset bytes differ from the reviewed digest")
    ledger = Path(ledger_path)
    if not ledger.is_absolute():
        raise Eval2Refused("Ledger path must be absolute")
    resolved = ledger.resolve()
    if any(resolved == r or r in resolved.parents for r in smoke.forbidden_ledger_roots()):
        raise Eval2Refused("Ledger must be outside temporary or automatically cleaned directories")
    if ledger.exists() or ledger.with_name(ledger.name + ".lock").exists():
        raise Eval2Refused("Ledger or lock already exists: manual reconciliation required; never resume or recreate")
    marker = Path(authorization_path).with_name(Path(authorization_path).name + ".consumed")
    if marker.exists():
        raise Eval2Refused("This authorisation was already used")
    try:
        raw = json.loads(Path(authorization_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Eval2Refused("Authorisation file is missing or malformed") from None
    auth = LiveAuthorization.from_file(authorization_path)
    if (not isinstance(raw, dict) or raw.get("binding") != BINDING or auth.experiment_id != EXPERIMENT_ID
            or auth.ceiling_usd != CEILING_USD or auth.dataset_sha256 != DATASET_SHA256
            or list(auth.allowed_models) != [MODEL]):
        raise Eval2Refused("Authorisation is not bound to this exact Stage 2 experiment")
    dataset = verify_dataset(DATASET, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    if dataset.sha256 != DATASET_SHA256 or len(dataset.case_ids) != 40:
        raise Eval2Refused("Verified EVAL2 dataset differs from the reviewed dataset")
    requests = prepared_requests(dataset, config)
    if len(requests) > MAX_REQUESTS or any(payload_findings(r["body"]) for r in requests):
        raise Eval2Refused("A prepared request exceeds the cap or contains a forbidden term")
    plan = pacing_and_budget(requests)
    if plan["worst_case_total_usd"] > CEILING_USD or plan["required_min_interval_seconds"] > MIN_INTERVAL_SECONDS:
        raise Eval2Refused("Ceiling or pacing is insufficient for the prepared requests")
    if not os.environ.get("GEMINI_API_KEY"):
        raise Eval2Refused("GEMINI_API_KEY is not set in the operator's environment")
    return auth, config, dataset, marker


def _run(client, dataset, config, *, pace_clock=None, pace_sleep=None) -> dict:
    kwargs = {"pace_clock": pace_clock, "pace_sleep": pace_sleep} if pace_clock else {}
    result = run_benchmark(config, dataset, client, variants_dir=PROMPT_DIR, provider_schema_file=LIGHT_SCHEMA_FILE,
                           response_transform=sanitized.to_canonical_ids, min_interval_seconds=MIN_INTERVAL_SECONDS,
                           stop_policy="eval", **kwargs)
    raw = json.loads(DATASET.read_text(encoding="utf-8")) if dataset.sha256 == DATASET_SHA256 else None
    status = {c["case_id"]: c.get("label_status", "unknown") for c in (raw or {"cases": []})["cases"]}
    report = stage2_report(result, dataset.cases(), status)
    report.update(experiment_id=EXPERIMENT_ID, model=MODEL, dataset_sha256=dataset.sha256,
                  requests_sent=client.requests_sent,
                  cost={"estimated_paid_equivalent_usd": result["estimated_cost_usd"],
                        "budget_charged_usd": result["budget_charged_usd"]},
                  note="Content-free: ids, statuses and numbers only. Application-side accounting, not an invoice.")
    return report


def run_live(authorization_path: Path, ledger_path: Path, confirmation: str, report_dir: Path | None = None) -> dict:
    auth, config, dataset, marker = preflight(authorization_path, ledger_path, confirmation)
    report_path = (Path(report_dir) if report_dir else Path(ledger_path).parent) / "EVAL2_LIVE_REPORT.json"
    if report_path.exists():
        raise Eval2Refused("Report file already exists")
    fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, json.dumps({"experiment_id": auth.experiment_id, "mode": MODE,
                             "ledger": str(Path(ledger_path).resolve())}).encode("utf-8"))
    os.close(fd)
    budget = ExperimentBudget.for_authorisation(auth, Path(ledger_path), mode="new")
    client = None
    try:
        grant = authorise_live(auth, dataset, [config], budget, max_attempts=MAX_REQUESTS)
        client = GeminiInteractionsClient(live_grant=grant)
        report = _run(client, dataset, config)
        report["mode"] = "live"
        fd = os.open(report_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.close(fd)
        return report
    finally:
        if client is not None:
            client.close()
        budget.close()


def sanitized_light_response(expected: dict) -> dict:
    """A correct provider answer: canonical labels expressed with the fictional ids, no schema_version."""
    back = {v: k for k, v in sanitized.ID_MAP.items()}
    out = json.loads(json.dumps(expected))
    out.pop("schema_version", None)
    out["category_ids"] = [back.get(x, x) for x in out["category_ids"]]
    out["subcategory_ids"] = [back.get(x, x) for x in out["subcategory_ids"]]
    return out


def mock_run(workdir: Path, respond=None, ceiling: float | None = None) -> tuple[dict, list[dict], list[float]]:
    """Offline run of the exact Stage 2 configuration (dataset verified through a test-fixture registry because the
    EVAL2 registration is not active). Returns the report, the captured request bodies and the simulated pauses."""
    _, config = load_plan()
    dataset = verify_dataset(DATASET, "facts", SyntheticRegistry.for_test_fixture(DATASET, "facts", {"gemini_harness"}))
    expected = {c["case_id"]: c["expected"] for c in dataset.cases()}
    usage = {"total_input_tokens": 8_200, "total_output_tokens": 900, "total_thought_tokens": 0}

    def default(request):
        ref = json.loads(json.loads(request.content)["input"].split("<email_non_fiable>\n")[1]
                         .split("\n</email_non_fiable>")[0])["message_ref"]
        return httpx.Response(200, json={"status": "completed", "usage": usage, "steps": [
            {"type": "model_output", "content": [{"type": "text",
                                                  "text": json.dumps(sanitized_light_response(expected[ref]))}]}]})

    responder = respond or default
    captured: list[dict] = []
    clock = {"t": 0.0}
    pauses: list[float] = []

    def fake_sleep(seconds):
        pauses.append(seconds)
        clock["t"] += seconds

    def handle(request):
        captured.append(json.loads(request.content))
        clock["t"] += 2.4  # simulated latency
        return responder(request)

    os.environ.setdefault(smoke.MOCK_KEY_ENV, "mock-not-a-key")
    with ExperimentBudget(EXPERIMENT_ID, ceiling or CEILING_USD, workdir / "eval2_ledger.jsonl",
                          clock=lambda: "mock-time", mode="new") as budget:
        client = GeminiInteractionsClient(transport=httpx.MockTransport(handle), budget=budget,
                                          api_key_env=smoke.MOCK_KEY_ENV, sleep=lambda s: None,
                                          clock=lambda: clock["t"])  # simulated latency (2.4 s), deterministic
        report = _run(client, dataset, config, pace_clock=lambda: clock["t"], pace_sleep=fake_sleep)
    report.update(mode="mock (no network)", pacing_plan=pacing_and_budget(prepared_requests(dataset, config)))
    return report, captured, pauses


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mock", action="store_true")
    mode.add_argument("--live", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--confirm", default="")
    args = parser.parse_args()
    if args.live:
        if not args.authorization or not args.ledger:
            parser.error("--live needs --authorization and --ledger")
        try:
            report = run_live(args.authorization, args.ledger, args.confirm)
        except Exception as exc:
            print(f"REFUSED/STOPPED: {smoke._safe_error(exc) if not isinstance(exc, Eval2Refused) else f'Eval2Refused: {exc}'}")
            return 2
        print(json.dumps({k: report[k] for k in ("accounting", "focus_views", "latency_seconds", "cost")}, indent=2))
        return 0 if not report["accounting"]["stop_reason"] else 1
    with tempfile.TemporaryDirectory() as tmp:
        report, captured, pauses = mock_run(Path(tmp))
    if args.write:
        MOCK_REPORT_DIR.mkdir(parents=True, exist_ok=True)
        (MOCK_REPORT_DIR / "MOCK_REPORT.json").write_bytes(
            (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    summary = {"requests_captured": len(captured), "accounting": report["accounting"],
               "primary_accuracy": report["all_cases"]["categories"]["primary_accuracy_end_to_end"],
               "pacing_plan": report["pacing_plan"], "min_pause_seconds": min(pauses) if pauses else None,
               "forbidden_terms_in_requests": sum(bool(payload_findings(b)) for b in captured)}
    print(json.dumps(summary, indent=2))
    return 0 if len(captured) == 40 and not summary["forbidden_terms_in_requests"] else 1


if __name__ == "__main__":
    sys.exit(main())
