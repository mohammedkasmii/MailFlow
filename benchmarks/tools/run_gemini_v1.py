#!/usr/bin/env python3
"""MailFlow V1 contract runs with gemini-3.5-flash-lite (thin pinned runner, two pinned profiles).

Profiles: "pilot-8" (default; P45-V1-PILOT-8, executed) and "eval2-40" (P45-V1-EVAL2-40, the full 40-case V1
development regression on the same registered EVAL2 dataset). Both use the same prompt, schema, configuration,
message date, pacing and zero retries; each has its own plan, case list, attempt cap, ceiling, confirmation phrase,
authorisation binding and report file.

Usage (repository root):
    python -X utf8 benchmarks/tools/run_gemini_v1.py [--profile eval2-40] --mock [--write]
    python -X utf8 benchmarks/tools/run_gemini_v1.py [--profile eval2-40] --live --authorization AUTH.json \\
        --ledger DURABLE_DIR/LEDGER.jsonl --confirm "RUN <EXPERIMENT_ID>: <N> REQUESTS TO gemini-3.5-flash-lite"

Reuses unchanged: canonical registry verification of the registered EVAL2 digest, screening, the adapter (internal
reservation, store false, zero retries), budget and ledger, authorise_live (attempt cap), pacing (5.1 s), the Stage 2
stop policy and the smoke/Stage 2 preflight helpers. V1-specific: the 12-field provider schema and prompt
(benchmarks/prompts/v1_sanitized), the V1 hard/soft validator, the Python record assembler and the V1 report.
The 8 cases are a pinned subset of the registered dataset (D9, no new registration). Summaries and quotes are
saved only because these are fictional evaluation runs (D8).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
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
from mailflow_benchmark.gemini.harness import gate, run_benchmark  # noqa: E402
from mailflow_benchmark.gemini.metrics import v1_report  # noqa: E402
from mailflow_benchmark.synthetic_boundary import SyntheticRegistry  # noqa: E402
from mailflow_benchmark.v1_contract import (MODEL_REVIEW_REASONS, RECORD_VERSION, assemble,  # noqa: E402
                                            validate_v1)

MODEL = "gemini-3.5-flash-lite"
DATASET = ROOT / "benchmarks/data/phase4_5_1/eval2_facts_dataset.json"
DATASET_SHA256 = "31e3fe08990be3de8be47643ad2be9e5cbb17f97f023a411e3e99cd5929dba9d"
PROMPT_DIR = ROOT / "benchmarks/prompts/v1_sanitized"
SYSTEM_FILE, SCHEMA_FILE = "compact_v1.system.md", "output_schema.v1.gemini.json"
PINNED_FILES = {
    SYSTEM_FILE: "6fdb8d9ca198404c77ef5fae065577279680e051e3c355c12b640d85c9758ba0",
    SCHEMA_FILE: "d929a812f3073d2a51b98a8abe48f8ab21b8c2f9c89ed15a4b94056b70b8f099",
    "user_template.txt": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
    "id_mapping.json": "a9fa69ad5ce42b06eb2b6a07a1e2f33e139d1f41815db6e9949eb52f3b35ea05",
}
# EVAL2 cases carry no received date; deadline facts are labelled relative to the message itself. The pilot therefore
# resolves deadlines against this pinned fictional message date (Africa/Casablanca, UTC+01:00 in December 2026),
# never against the execution date. Production would use the Gmail received timestamp.
MESSAGE_DATETIME = datetime(2026, 12, 1, 9, 0, tzinfo=timezone(timedelta(hours=1)))
MIN_INTERVAL_SECONDS = 5.1
TARGET_RPM, TPM_LIMIT, TPM_SAFETY = 12, 250_000, 0.8
PINNED_CONFIG = {"experiment_id": "V1-LITE", "model": MODEL, "prompt_variant": "compact_v1",
                 "thinking_level": "minimal", "max_output_tokens": 4096, "timeout_seconds": 60, "max_retries": 0,
                 "backoff_seconds": 0.0, "repeats": 1, "escalation_model": None, "escalation_thinking_level": None,
                 "escalation_triggers": [], "price_date": "2027-01-01"}
EXPERIMENTS = ROOT / "benchmarks/prompts/phase4_5/experiments"
# Pinned profiles. Only these values differ; everything above is shared and pinned.
PROFILES = {
    "pilot-8": {"EXPERIMENT_ID": "P45-V1-PILOT-8", "MODE": "v1_pilot_8", "PLAN": EXPERIMENTS / "stage_v1_pilot_8.json",
                "PILOT_CASES": ("EVAL2-01", "EVAL2-04", "EVAL2-08", "EVAL2-10", "EVAL2-12", "EVAL2-15", "EVAL2-17",
                                "EVAL2-34"),
                "CEILING_USD": 0.25, "REPORT_NAME": "V1_PILOT_LIVE_REPORT.json",
                "MOCK_REPORT_DIR": ROOT / "benchmarks/reports/v1_pilot_mock"},
    "eval2-40": {"EXPERIMENT_ID": "P45-V1-EVAL2-40", "MODE": "v1_eval2_40", "PLAN": EXPERIMENTS / "stage_v1_eval2_40.json",
                 "PILOT_CASES": tuple(f"EVAL2-{i:02d}" for i in range(1, 41)),
                 "CEILING_USD": 1.0, "REPORT_NAME": "V1_EVAL2_LIVE_REPORT.json",
                 "MOCK_REPORT_DIR": ROOT / "benchmarks/reports/v1_eval2_mock"},
}


def profile_globals(name: str) -> dict:
    """Module values for a pinned profile (PILOT_CASES = the profile's pinned case list)."""
    prof = dict(PROFILES[name])
    cases, ceiling = prof["PILOT_CASES"], prof["CEILING_USD"]
    prof.update(
        PROFILE=name, MAX_REQUESTS=len(cases),
        CONFIRMATION=f"RUN {prof['EXPERIMENT_ID']}: {len(cases)} REQUESTS TO {MODEL}",
        BINDING={
            "mode": prof["MODE"], "model": MODEL, "max_requests": len(cases), "case_ids": list(cases),
            "max_output_tokens": 4096, "dataset_sha256": DATASET_SHA256, "system_sha256": PINNED_FILES[SYSTEM_FILE],
            "schema_file": SCHEMA_FILE, "schema_sha256": PINNED_FILES[SCHEMA_FILE],
            "user_template_sha256": PINNED_FILES["user_template.txt"],
            "id_mapping_sha256": PINNED_FILES["id_mapping.json"], "record_version": RECORD_VERSION,
            "message_datetime": MESSAGE_DATETIME.isoformat(), "min_interval_seconds": MIN_INTERVAL_SECONDS,
            "ceiling_usd": ceiling,
        })
    return prof


def select_profile(name: str) -> None:
    """Select the pinned profile once, before any other call (the CLI does this from --profile)."""
    globals().update(profile_globals(name))


select_profile("pilot-8")


class V1Refused(RuntimeError):
    """The V1 pilot refused to start (content-free message)."""


def _taxonomy():
    tax = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
    return ({c["id"] for c in tax["categories"]},
            {s["id"]: c["id"] for c in tax["categories"] for s in c["subcategories"]})


def make_validator():
    categories, sub_parent = _taxonomy()
    return lambda case_id, screened, parsed: validate_v1(parsed, screened, categories, sub_parent)


def load_plan() -> tuple[dict, ExperimentConfig]:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    configs = ExperimentConfig.from_file(PLAN)
    if [c.to_dict() for c in configs] != [PINNED_CONFIG]:
        raise V1Refused("V1 pilot plan configuration differs from the reviewed configuration")
    if (plan.get("experiment_id") != EXPERIMENT_ID or plan.get("mode") != MODE or plan.get("case_ids") != list(PILOT_CASES)
            or plan.get("reservation_ceiling_usd") != CEILING_USD or plan.get("max_http_attempts") != MAX_REQUESTS
            or plan.get("min_interval_seconds") != MIN_INTERVAL_SECONDS):
        raise V1Refused("V1 pilot plan identity, cases, ceiling, attempt cap or pacing differs from the reviewed values")
    return plan, configs[0]


def _template() -> str:
    return (PROMPT_DIR / "user_template.txt").read_text(encoding="utf-8").rstrip("\n")


def prepared_requests(dataset, config: ExperimentConfig) -> list[dict]:
    system = (PROMPT_DIR / SYSTEM_FILE).read_text(encoding="utf-8")
    schema_text = (PROMPT_DIR / SCHEMA_FILE).read_text(encoding="utf-8")
    out = []
    for case in dataset.cases():
        if case["case_id"] not in PILOT_CASES:
            continue
        user, _, _ = gate(case["case_id"], case["input"], _template())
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
    return {"requests": len(requests), "worst_case_total_usd": round(sum(worst), 7),
            "worst_case_max_per_request_usd": round(max(worst), 7),
            "required_min_interval_seconds": round(max(60 / TARGET_RPM, tpm_interval), 3),
            "effective_rpm": round(60 / MIN_INTERVAL_SECONDS, 2),
            "conservative_tpm": round(max(r["conservative_tokens"] for r in requests) * 60 / MIN_INTERVAL_SECONDS)}


def payload_findings(body: dict) -> list[str]:
    found = sanitized.scan({"system": body["system_instruction"], "input": body["input"],
                            "schema": json.dumps(body["response_format"]["schema"], ensure_ascii=False)})
    return sorted({x for v in found.values() for x in v})


def _run(client, dataset, config, *, pace_clock=None, pace_sleep=None) -> dict:
    kwargs = {"pace_clock": pace_clock, "pace_sleep": pace_sleep} if pace_clock else {}
    result = run_benchmark(config, dataset, client, variants_dir=PROMPT_DIR, provider_schema_file=SCHEMA_FILE,
                           response_transform=sanitized.to_canonical_ids, validator=make_validator(),
                           min_interval_seconds=MIN_INTERVAL_SECONDS, stop_policy="eval", case_ids=PILOT_CASES, **kwargs)
    cases = {c["case_id"]: c for c in dataset.cases()}
    records_v1 = {}
    for r in result["records"]:
        _, screened, _ = gate(r["case_id"], cases[r["case_id"]]["input"], _template())
        email = screened or {**cases[r["case_id"]]["input"], "message_ref": r["case_id"]}
        if r["final_status"] in ("valid", "contract_violation"):
            hard, soft, output = r["violations"], r.get("soft_findings", []), r["final_output"]
        else:
            hard, soft, output = [f"V1-H-NO-OUTPUT:{r['final_status']}"], [], None
        records_v1[r["case_id"]] = assemble(output, email, hard, soft, MESSAGE_DATETIME, store_content=True)
    raw = json.loads(DATASET.read_text(encoding="utf-8"))
    status = {c["case_id"]: c.get("label_status", "unknown") for c in raw["cases"]}
    pilot_cases = [c for c in dataset.cases() if c["case_id"] in PILOT_CASES]
    report = v1_report(result, pilot_cases, records_v1, status, fictional=True)
    report.update(experiment_id=EXPERIMENT_ID, model=MODEL, dataset_sha256=dataset.sha256,
                  requests_sent=client.requests_sent, message_datetime=MESSAGE_DATETIME.isoformat(),
                  cost={"estimated_paid_equivalent_usd": result["estimated_cost_usd"],
                        "budget_charged_usd": result["budget_charged_usd"]},
                  note="Fictional evaluation run: summaries and quotes stored (D8). Application-side accounting.")
    return report


def preflight(authorization_path: Path, ledger_path: Path, confirmation: str):
    if confirmation != CONFIRMATION:
        raise V1Refused("Operator confirmation phrase is missing or different")
    _, config = load_plan()
    if smoke.request_policy_violations([config]):
        raise V1Refused("Request policy differs from the reviewed policy")
    for name, digest in PINNED_FILES.items():
        if smoke._sha(PROMPT_DIR / name) != digest:
            raise V1Refused("V1 prompt, schema, template or id mapping differs from the reviewed files")
    if smoke._sha(DATASET) != DATASET_SHA256:
        raise V1Refused("EVAL2 dataset bytes differ from the reviewed digest")
    ledger = Path(ledger_path)
    if not ledger.is_absolute():
        raise V1Refused("Ledger path must be absolute")
    resolved = ledger.resolve()
    if any(resolved == r or r in resolved.parents for r in smoke.forbidden_ledger_roots()):
        raise V1Refused("Ledger must be outside temporary or automatically cleaned directories")
    if ledger.exists() or ledger.with_name(ledger.name + ".lock").exists():
        raise V1Refused("Ledger or lock already exists: manual reconciliation required; never resume or recreate")
    marker = Path(authorization_path).with_name(Path(authorization_path).name + ".consumed")
    if marker.exists():
        raise V1Refused("This authorisation was already used")
    try:
        raw = json.loads(Path(authorization_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise V1Refused("Authorisation file is missing or malformed") from None
    auth = LiveAuthorization.from_file(authorization_path)
    if (not isinstance(raw, dict) or raw.get("binding") != BINDING or auth.experiment_id != EXPERIMENT_ID
            or auth.ceiling_usd != CEILING_USD or auth.dataset_sha256 != DATASET_SHA256
            or list(auth.allowed_models) != [MODEL]):
        raise V1Refused("Authorisation is not bound to this exact V1 pilot")
    dataset = verify_dataset(DATASET, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    if dataset.sha256 != DATASET_SHA256 or not set(PILOT_CASES) <= set(dataset.case_ids):
        raise V1Refused("Verified EVAL2 dataset does not contain the pinned pilot cases")
    requests = prepared_requests(dataset, config)
    if len(requests) != MAX_REQUESTS or any(payload_findings(r["body"]) for r in requests):
        raise V1Refused("A prepared request is held, missing or contains a forbidden term")
    plan = pacing_and_budget(requests)
    if plan["worst_case_total_usd"] > CEILING_USD or plan["required_min_interval_seconds"] > MIN_INTERVAL_SECONDS:
        raise V1Refused("Ceiling or pacing is insufficient for the prepared requests")
    if not os.environ.get("GEMINI_API_KEY"):
        raise V1Refused("GEMINI_API_KEY is not set in the operator's environment")
    return auth, config, dataset, marker


def run_live(authorization_path: Path, ledger_path: Path, confirmation: str) -> dict:
    auth, config, dataset, marker = preflight(authorization_path, ledger_path, confirmation)
    report_path = Path(ledger_path).parent / REPORT_NAME
    if report_path.exists():
        raise V1Refused("Report file already exists")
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


def v1_answer(expected: dict) -> dict:
    """A correct V1 provider answer derived from the canonical labels (mock only): fictional ids, verbatim quotes."""
    back = {v: k for k, v in sanitized.ID_MAP.items()}
    quotes = {e["evidence_id"]: e["quote"] for e in expected["evidence"]
              if e["source"] in ("SUBJECT", "CURRENT_BODY")}
    def fact(item):
        q = next((quotes[i] for i in item["evidence_ids"] if i in quotes), None)
        return {"value": item["value"], "quote": q if item["value"] is True else None}
    uf = expected["urgency_facts"]
    return {
        "primary_category_id": expected["primary_category_id"],
        "category_ids": [back.get(x, x) for x in expected["category_ids"]],
        "subcategory_ids": [back.get(x, x) for x in expected["subcategory_ids"]],
        "summary_fr": expected["email_summary_fr"], "action_required": expected["business_action_required"],
        "requested_actions": expected["intent_ids"], "request_quote": next(iter(quotes.values()), None),
        "deadline": {"today_or_past": uf["deadline_today_or_past"]["value"], "text": uf["deadline_text"]},
        "vehicle_immobilised": fact(uf["vehicle_immobilised"]),
        "complaint_or_escalation": fact(uf["escalation_or_complaint"]),
        "is_reminder": fact(expected["reminder_signals"]["is_reminder"]),
        "review_reasons": [r for r in expected["review_reasons"] if r in MODEL_REVIEW_REASONS],
    }


def mock_run(workdir: Path, respond=None, ceiling: float | None = None) -> tuple[dict, list[dict], list[float]]:
    """Offline run of the exact pilot configuration (HTTP mocked). Returns report, captured bodies, pauses."""
    _, config = load_plan()
    dataset = verify_dataset(DATASET, "facts", SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    expected = {c["case_id"]: c["expected"] for c in dataset.cases()}
    usage = {"total_input_tokens": 7_000, "total_output_tokens": 350, "total_thought_tokens": 0}

    def ref_of(request):
        return json.loads(json.loads(request.content)["input"].split("<email_non_fiable>\n")[1]
                          .split("\n</email_non_fiable>")[0])["message_ref"]

    def default(request):
        return httpx.Response(200, json={"status": "completed", "usage": usage, "steps": [
            {"type": "model_output", "content": [{"type": "text", "text": json.dumps(v1_answer(expected[ref_of(request)]))}]}]})

    responder = respond or default
    captured, pauses, clock = [], [], {"t": 0.0}

    def fake_sleep(seconds):
        pauses.append(seconds)
        clock["t"] += seconds

    def handle(request):
        captured.append(json.loads(request.content))
        clock["t"] += 2.4
        return responder(request)

    os.environ.setdefault(smoke.MOCK_KEY_ENV, "mock-not-a-key")
    with ExperimentBudget(EXPERIMENT_ID, ceiling or CEILING_USD, workdir / "v1_pilot_ledger.jsonl",
                          clock=lambda: "mock-time", mode="new") as budget:
        client = GeminiInteractionsClient(transport=httpx.MockTransport(handle), budget=budget,
                                          api_key_env=smoke.MOCK_KEY_ENV, sleep=lambda s: None, clock=lambda: clock["t"])
        report = _run(client, dataset, config, pace_clock=lambda: clock["t"], pace_sleep=fake_sleep)
    report.update(mode="mock (no network)", pacing_plan=pacing_and_budget(prepared_requests(dataset, config)))
    return report, captured, pauses


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=sorted(PROFILES), default="pilot-8")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mock", action="store_true")
    mode.add_argument("--live", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--confirm", default="")
    args = parser.parse_args()
    select_profile(args.profile)
    if args.live:
        if not args.authorization or not args.ledger:
            parser.error("--live needs --authorization and --ledger")
        try:
            report = run_live(args.authorization, args.ledger, args.confirm)
        except V1Refused as exc:
            print(f"REFUSED/STOPPED: V1Refused: {exc}")
            return 2
        except Exception as exc:
            print(f"REFUSED/STOPPED: {smoke._safe_error(exc)}")
            return 2
        print(json.dumps({k: report[k] for k in ("accounting", "pilot_gates", "pilot_gates_passed", "categories",
                                                 "hard_violations_by_rule", "soft_findings_by_rule")}, indent=2,
                         ensure_ascii=False, default=str)[:4000])
        return 0 if report["pilot_gates_passed"] else 1
    with tempfile.TemporaryDirectory() as tmp:
        report, captured, pauses = mock_run(Path(tmp))
    if args.write:
        MOCK_REPORT_DIR.mkdir(parents=True, exist_ok=True)
        (MOCK_REPORT_DIR / "MOCK_REPORT.json").write_bytes(
            (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    summary = {"profile": PROFILE, "experiment_id": EXPERIMENT_ID, "requests_captured": len(captured),
               "accounting": report["accounting"],
               "pilot_gates": report["pilot_gates"], "pacing_plan": report["pacing_plan"],
               "forbidden_terms_in_requests": sum(bool(payload_findings(b)) for b in captured)}
    print(json.dumps(summary, indent=2))
    return 0 if len(captured) == MAX_REQUESTS and report["pilot_gates_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
