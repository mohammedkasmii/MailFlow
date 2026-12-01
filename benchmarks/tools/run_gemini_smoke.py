#!/usr/bin/env python3
"""Stage 1 two-request compatibility smoke test (Phase 4.5.1, constrained live entry point Phase 4.5.2).

Usage (repository root):
    python -X utf8 benchmarks/tools/run_gemini_smoke.py --mock [--write]
        Offline, mocked transport. --write saves benchmarks/reports/phase4_5_1/SMOKE_MOCK_REPORT.json.

    python -X utf8 benchmarks/tools/run_gemini_smoke.py --live --authorization AUTH.json \
        --ledger DURABLE_DIR/ledger.jsonl --confirm "RUN P45-STAGE1-SMOKE MAX 0.25 USD"
        PREPARED, NOT EXECUTED in Phase 4.5.2. Refuses unless EVERY pinned condition below holds, including
        a reviewed registration of the exact smoke dataset digest in the canonical registry.

Pinned live conditions (any difference refuses before a ledger, marker or HTTP client is created):
- dataset benchmarks/data/phase4_5_1/smoke_case.json with SHA-256 SMOKE_SHA256, kind "facts", entry point
  "gemini_harness", registered in the canonical registry AND in REVIEWED_SCOPES;
- exactly two configurations: gemini-3.5-flash-lite (minimal) then gemini-3.8-flash (low); identical
  compact prompt, schema and user template (pinned SHA-256); zero retries; one repeat; 4,096 output
  tokens; no escalation; store false, no tools, grounding or previous interaction (static body check);
- at most two HTTP attempts in total (enforced by the client through the grant);
- LiveAuthorization for experiment P45-STAGE1-SMOKE, ceiling exactly 0.25 USD, the pinned dataset digest,
  exactly the two models; worst-case reservation of both requests <= ceiling;
- a NEW ledger outside temporary directories (an existing ledger, lock or consumed authorisation refuses:
  no silent recreation, no restart; manual reconciliation first);
- the exact operator confirmation phrase and GEMINI_API_KEY in the environment.
The run stops after the first request if ANY compatibility check fails (no retry, no fallback model).
Spending figures are application-side safeguards, not a guaranteed provider invoice cap.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks" / "src"))
from mailflow_benchmark import synthetic_boundary  # noqa: E402
from mailflow_benchmark.gemini.adapter import GeminiInteractionsClient, build_request  # noqa: E402
from mailflow_benchmark.gemini.budget import (ExperimentBudget, LiveAuthorization, input_upper_bound,  # noqa: E402
                                              inspect_ledger, worst_case_cost_usd)
from mailflow_benchmark.gemini.config import ExperimentConfig  # noqa: E402
from mailflow_benchmark.gemini.execution import authorise_live, verify_dataset  # noqa: E402
from mailflow_benchmark.gemini.harness import VARIANTS_DIR, gate, run_benchmark  # noqa: E402
from mailflow_benchmark.synthetic_boundary import SyntheticRegistry  # noqa: E402

PLAN = ROOT / "benchmarks/prompts/phase4_5/experiments/stage1_smoke.json"
REPORT = ROOT / "benchmarks/reports/phase4_5_1/SMOKE_MOCK_REPORT.json"
ALLOWED_BODY_KEYS = {"model", "store", "system_instruction", "input", "response_format", "generation_config"}
MOCK_KEY_ENV = "MAILFLOW_SMOKE_MOCK_KEY"

# ---- pinned live conditions (reviewed values; changing any of them needs a new review) ------------------
SMOKE_EXPERIMENT_ID = "P45-STAGE1-SMOKE"
SMOKE_DATASET = ROOT / "benchmarks/data/phase4_5_1/smoke_case.json"
SMOKE_SHA256 = "81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4"
SMOKE_KIND, SMOKE_ENTRY_POINT = "facts", "gemini_harness"
SMOKE_CEILING_USD = 0.25
MAX_HTTP_ATTEMPTS = 2
CONFIRMATION = "RUN P45-STAGE1-SMOKE MAX 0.25 USD"
PINNED_PROMPT_FILES = {
    "compact.system.md": "66e0537799c3dfd881eb53d76c7738452ff4cb00327ffbedb24a8e0c90902ec4",
    "output_schema.gemini.json": "84957267b21c180ea037ff722bcf8a9342d1da2b5be40da1b2abe91cd6b15139",
    "user_template.txt": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
}
_COMMON = {"prompt_variant": "compact", "max_output_tokens": 4096, "timeout_seconds": 60, "max_retries": 0,
           "backoff_seconds": 0.0, "repeats": 1, "escalation_model": None, "escalation_thinking_level": None,
           "escalation_triggers": [], "price_date": "2027-01-01"}
PINNED_CONFIGS = [
    {"experiment_id": "S1-LITE", "model": "gemini-3.5-flash-lite", "thinking_level": "minimal", **_COMMON},
    {"experiment_id": "S1-FLASH", "model": "gemini-3.8-flash", "thinking_level": "low", **_COMMON},
]


class SmokeRefused(RuntimeError):
    """The constrained live smoke entry point refused to start (content-free message)."""


def load_plan(path: Path = PLAN) -> tuple[dict, list[ExperimentConfig]]:
    plan = json.loads(path.read_text(encoding="utf-8"))
    configs = ExperimentConfig.from_file(path)
    if len(configs) != 2 or any(c.max_retries != 0 or c.repeats != 1 or c.max_output_tokens != 4096 for c in configs):
        raise ValueError("Smoke plan must be exactly two single requests without automatic retries")
    if len({c.prompt_variant for c in configs}) != 1 or any(c.escalation_model for c in configs):
        raise ValueError("Smoke requests must use identical instructions and no fallback model")
    if not 0 < plan["reservation_ceiling_usd"] <= 0.25:
        raise ValueError("Smoke reservation ceiling must be positive and at most 0.25 USD")
    return plan, configs


def request_policy_violations(configs: list[ExperimentConfig]) -> list[str]:
    """Static check of the exact request bodies: store false, no tools/grounding/previous id/caching."""
    problems = []
    for c in configs:
        body = build_request(c.model, "S", "U", {"type": "object"}, c.thinking_level, c.max_output_tokens)
        if set(body) != ALLOWED_BODY_KEYS:
            problems.append(f"{c.experiment_id}: unexpected request keys")
        if body["store"] is not False:
            problems.append(f"{c.experiment_id}: store is not false")
        if body["generation_config"] != {"thinking_level": c.thinking_level, "max_output_tokens": 4096}:
            problems.append(f"{c.experiment_id}: generation_config differs")
    return problems


def _texts(case: dict, config: ExperimentConfig, variants_dir: Path) -> tuple[str, str | None, str]:
    template = (variants_dir / "user_template.txt").read_text(encoding="utf-8").rstrip("\n")
    system = (variants_dir / f"{config.prompt_variant}.system.md").read_text(encoding="utf-8")
    schema = (variants_dir / "output_schema.gemini.json").read_text(encoding="utf-8")
    user, _, _ = gate(case["case_id"], case["input"], template)
    return system, user, schema


def worst_case_plan_usd(case: dict, configs: list[ExperimentConfig], variants_dir: Path = VARIANTS_DIR) -> list[float]:
    out = []
    for c in configs:
        system, user, schema = _texts(case, c, variants_dir)
        if user is None:
            raise SmokeRefused("Smoke case is held by screening")
        out.append(worst_case_cost_usd(c.model, input_upper_bound(system=system, user=user, schema_json=schema),
                                       c.max_output_tokens))
    return out


def evaluate(result: dict, case: dict, config: ExperimentConfig, variants_dir: Path = VARIANTS_DIR) -> dict:
    """Content-free verification of one smoke request."""
    record = result["records"][0]
    call = record["calls"][0] if record["calls"] else None
    system, user, schema = _texts(case, config, variants_dir)
    bound = input_upper_bound(system=system, user=user, schema_json=schema) if user else None
    usage = (call or {}).get("usage") or {}
    reported = set(usage.get("_reported", []))
    checks = {
        "request_accepted": bool(call) and call["http_status"] == 200,
        "schema_accepted": bool(call) and call["http_status"] == 200 and call["status"] != "model_failed",
        "json_parsed": bool(call) and call["status"] == "completed_json",
        "local_contract_valid": record["final_status"] == "valid",
        "usage_metadata_present": {"input_tokens", "output_tokens", "thought_tokens"} <= reported,
        "input_tokens_within_reserved_bound": bool(bound) and "input_tokens" in reported and usage["input_tokens"] <= bound,
        "output_and_thinking_within_max_output": {"output_tokens", "thought_tokens"} <= reported
            and usage["output_tokens"] + usage["thought_tokens"] <= config.max_output_tokens,
        "correlation": bool(record["final_output"]) and record["final_output"].get("message_ref") == case["case_id"]
            and bool(record["request_id"]),
        "latency_recorded": bool(call) and call["latency_seconds"] > 0,
        "cost_reconciled_within_reservation": bool(call) and call["budget_reconciled"] == [True]
            and call["budget_charged_usd"] <= call["budget_reserved_usd"],
    }
    return {"experiment_id": config.experiment_id, "model": config.model, "http_status": call["http_status"] if call else None,
            "status": record["final_status"], "attempts": call["attempts"] if call else 0,
            "input_upper_bound_tokens": bound, "usage": {k: v for k, v in usage.items() if k != "_reported"},
            "usage_fields_reported": sorted(reported),
            "estimated_cost_usd": call["cost_usd_estimated"] if call else None,
            "reserved_usd": call["budget_reserved_usd"] if call else None,
            "charged_usd": call["budget_charged_usd"] if call else None,
            "latency_seconds": call["latency_seconds"] if call else None,
            "violations": len(record["violations"]), "checks": checks, "passed": all(checks.values())}


def run_smoke(client: GeminiInteractionsClient, dataset, configs: list[ExperimentConfig],
              variants_dir: Path = VARIANTS_DIR) -> dict:
    """Run the requests in order; stop at the FIRST failed compatibility check (no retry, no fallback)."""
    budget = client.budget
    if budget is None:
        raise SmokeRefused("The smoke test always runs with a budget attached to the client")
    case = dataset.cases()[0]
    outcomes, stopped = [], None
    for config in configs:
        result = run_benchmark(config, dataset, client, variants_dir=variants_dir)
        outcome = evaluate(result, case, config, variants_dir)
        outcomes.append(outcome)
        if not outcome["passed"]:
            failed = sorted(k for k, ok in outcome["checks"].items() if not ok)
            stopped = (f"{config.experiment_id} failed: {', '.join(failed)}. Stopped: no retry, no further "
                       f"request, no schema change")
            break
        if result["stopped_on_budget"] or result["budget_halted"]:
            stopped = f"{config.experiment_id}: budget refused or halted"
            break
    return {"stage": 1, "requests_sent": client.requests_sent, "stopped": stopped, "outcomes": outcomes,
            "all_passed": not stopped and len(outcomes) == len(configs) and all(o["passed"] for o in outcomes),
            "budget": {"ceiling_usd": budget.ceiling, "charged_usd": round(budget.spent, 8),
                       "remaining_usd": round(budget.remaining, 8), "halted": budget.halted},
            "note": "Application-side accounting; not a guaranteed provider invoice cap."}


# ---- mocked run --------------------------------------------------------------------------------------------
def mock_transport(expected: dict, usage: dict) -> httpx.MockTransport:
    def handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"id": "mock-interaction", "status": "completed",
                                         "steps": [{"type": "model_output",
                                                    "content": [{"type": "text", "text": json.dumps(expected)}]}],
                                         "usage": usage})
    return httpx.MockTransport(handle)


def mock_run(workdir: Path) -> dict:
    plan, configs = load_plan()
    dataset_path = ROOT / plan["dataset"]["path"]
    registry = SyntheticRegistry.for_test_fixture(dataset_path, "facts", entry_points={"gemini_harness"})
    dataset = verify_dataset(dataset_path, "facts", registry)
    expected = dataset.cases()[0]["expected"]
    usage = {"total_input_tokens": 9_800, "total_output_tokens": 900, "total_thought_tokens": 150, "total_tokens": 10_850}
    os.environ.setdefault(MOCK_KEY_ENV, "mock-not-a-key")
    ticks = iter(x * 0.5 for x in range(1000))
    with ExperimentBudget(plan["experiment_id"], plan["reservation_ceiling_usd"], workdir / "smoke_ledger.jsonl",
                          clock=lambda: "mock-time", mode="new") as budget:
        client = GeminiInteractionsClient(transport=mock_transport(expected, usage), budget=budget,
                                          api_key_env=MOCK_KEY_ENV, clock=lambda: next(ticks))
        report = run_smoke(client, dataset, configs)
    report.update(mode="mock (no network)", dataset_sha256=dataset.sha256,
                  request_policy_violations=request_policy_violations(configs))
    return report


# ---- constrained live entry point (prepared; not executed in Phase 4.5.2) ----------------------------------
def forbidden_ledger_roots() -> list[Path]:
    roots = {Path(tempfile.gettempdir())}
    for var in ("TEMP", "TMP", "TMPDIR"):
        if os.environ.get(var):
            roots.add(Path(os.environ[var]))
    if os.environ.get("LOCALAPPDATA"):
        roots.add(Path(os.environ["LOCALAPPDATA"]) / "Temp")
    roots.update({Path("/tmp"), Path("/var/tmp")})
    return [r.resolve() for r in roots]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preflight(authorization_path: Path, ledger_path: Path, confirmation: str,
              variants_dir: Path = VARIANTS_DIR) -> tuple[LiveAuthorization, list[ExperimentConfig], object, Path]:
    """Every check that needs no side effect. Raises SmokeRefused (or a boundary error) on the first failure."""
    if confirmation != CONFIRMATION:
        raise SmokeRefused("Operator confirmation phrase is missing or different")
    plan, configs = load_plan()
    if plan["experiment_id"] != SMOKE_EXPERIMENT_ID or plan["reservation_ceiling_usd"] != SMOKE_CEILING_USD:
        raise SmokeRefused("Smoke plan identity or ceiling differs from the reviewed values")
    if [c.to_dict() for c in configs] != PINNED_CONFIGS:
        raise SmokeRefused("Smoke configurations differ from the reviewed configurations")
    if request_policy_violations(configs):
        raise SmokeRefused("Request policy differs from the reviewed policy")
    for name, digest in PINNED_PROMPT_FILES.items():
        if _sha(variants_dir / name) != digest:
            raise SmokeRefused("Prompt, schema or template differs from the reviewed files")
    if _sha(SMOKE_DATASET) != SMOKE_SHA256:
        raise SmokeRefused("Smoke dataset bytes differ from the reviewed digest")
    ledger = Path(ledger_path)
    if not ledger.is_absolute():
        raise SmokeRefused("Ledger path must be absolute")
    resolved = ledger.resolve()
    if any(resolved == r or r in resolved.parents for r in forbidden_ledger_roots()):
        raise SmokeRefused("Ledger must be outside temporary or automatically cleaned directories")
    lock = ledger.with_name(ledger.name + ".lock")
    if ledger.exists() or lock.exists():
        raise SmokeRefused("Ledger or lock already exists: manual reconciliation required; never resume or recreate")
    marker = Path(authorization_path).with_name(Path(authorization_path).name + ".consumed")
    if marker.exists():
        raise SmokeRefused("This authorisation was already used: manual reconciliation and a new authorisation required")
    auth = LiveAuthorization.from_file(authorization_path)
    if (auth.experiment_id != SMOKE_EXPERIMENT_ID or auth.ceiling_usd != SMOKE_CEILING_USD
            or auth.dataset_sha256 != SMOKE_SHA256 or set(auth.allowed_models) != {c.model for c in configs}
            or len(auth.allowed_models) != 2):
        raise SmokeRefused("Authorisation does not match the reviewed smoke experiment")
    canonical = SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH)
    dataset = verify_dataset(SMOKE_DATASET, SMOKE_KIND, canonical)  # refuses until the reviewed registration
    if dataset.sha256 != SMOKE_SHA256 or len(dataset.case_ids) != 1:
        raise SmokeRefused("Verified smoke dataset differs from the reviewed dataset")
    if sum(worst_case_plan_usd(dataset.cases()[0], configs, variants_dir)) > SMOKE_CEILING_USD:
        raise SmokeRefused("Worst-case reservation of the two requests exceeds the ceiling")
    if not os.environ.get("GEMINI_API_KEY"):
        raise SmokeRefused("GEMINI_API_KEY is not set in the operator's environment")
    return auth, configs, dataset, marker


def run_live_smoke(authorization_path: Path, ledger_path: Path, confirmation: str,
                   report_path: Path | None = None) -> dict:
    auth, configs, dataset, marker = preflight(authorization_path, ledger_path, confirmation)
    report_path = Path(report_path) if report_path else Path(ledger_path).with_name("SMOKE_LIVE_REPORT.json")
    if report_path.exists():
        raise SmokeRefused("Report file already exists")
    fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)  # the authorisation is consumed from here on
    os.write(fd, json.dumps({"experiment_id": auth.experiment_id, "ledger": str(Path(ledger_path).resolve()),
                             "authorisation_reference": auth.authorisation_reference}).encode("utf-8"))
    os.close(fd)
    budget = ExperimentBudget.for_authorisation(auth, Path(ledger_path), mode="new")
    client = None
    try:
        grant = authorise_live(auth, dataset, configs, budget, max_attempts=MAX_HTTP_ATTEMPTS)
        client = GeminiInteractionsClient(live_grant=grant)
        report = run_smoke(client, dataset, configs)
        report.update(mode="live", dataset_sha256=dataset.sha256, experiment_id=auth.experiment_id,
                      authorisation_reference=auth.authorisation_reference)
        if report["requests_sent"] > MAX_HTTP_ATTEMPTS:  # cannot happen: the client enforces the cap
            report["stopped"] = "attempt cap exceeded"
        fd = os.open(report_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.close(fd)
        return report
    finally:
        if client is not None:
            client.close()
        budget.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mock", action="store_true", help="offline mocked run")
    mode.add_argument("--live", action="store_true", help="constrained live run (needs every pinned condition)")
    mode.add_argument("--inspect-ledger", type=Path, metavar="LEDGER",
                      help="read-only manual reconciliation: verify the hash chain and print totals")
    parser.add_argument("--write", action="store_true", help="mock only: save the mocked report")
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--confirm", default="")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.inspect_ledger:
        try:
            print(json.dumps(inspect_ledger(args.inspect_ledger), indent=2))
        except Exception as exc:
            print(f"LEDGER NOT USABLE: {type(exc).__name__}: {exc}")
            return 2
        return 0
    if args.live:
        if not args.authorization or not args.ledger:
            parser.error("--live needs --authorization and --ledger")
        try:
            report = run_live_smoke(args.authorization, args.ledger, args.confirm, args.report)
        except Exception as exc:  # content-free: class name and our own message only
            print(f"REFUSED/STOPPED: {type(exc).__name__}: {exc}")
            return 2
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["all_passed"] else 1
    with tempfile.TemporaryDirectory() as tmp:
        report = mock_run(Path(tmp))
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.write:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_bytes(text.encode("utf-8"))
    print(text)
    return 0 if report["all_passed"] and not report["request_policy_violations"] else 1


if __name__ == "__main__":
    sys.exit(main())
