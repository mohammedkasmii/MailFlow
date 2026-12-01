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

Two-request mode status: FAIL-CLOSED. Its compact payload contains names whose confidentiality is pending
an owner decision (docs/PHASE_4_3_1_COMPLETION_REPORT.md §6). It refuses until COMPACT_PAYLOAD_OWNER_APPROVED
is set by a reviewed change recording that decision.

ONE-REQUEST FREE-TIER COMPATIBILITY MODE (separately pinned):
    python -X utf8 benchmarks/tools/run_gemini_smoke.py --mock-one-request [--write]
    python -X utf8 benchmarks/tools/run_gemini_smoke.py --live-one-request --authorization ONE_AUTH.json \
        --ledger DURABLE_DIR/one_request_ledger.jsonl \
        --confirm "RUN P45-FREE-TIER-ONE-REQUEST-LIGHT: ONE REQUEST TO gemini-3.5-flash-lite"
- experiment P45-FREE-TIER-ONE-REQUEST-LIGHT (the earlier P45-FREE-TIER-ONE-REQUEST is consumed): the
  LIGHTWEIGHT provider schema (compat_synthetic/output_schema.light.gemini.json) is bound, scanned, bounded,
  reserved for and transmitted; the response is mapped to the canonical contract and fully validated locally;
- exactly one case (the registered smoke case), exactly ONE HTTP attempt to gemini-3.5-flash-lite, thinking
  minimal, 4,096 output tokens, 60 s, zero retries, no escalation, fallback or second model, store false;
- synthetic-only payload (benchmarks/prompts/compat_synthetic, pinned hashes): no knowledge-base content, no
  canonical id; the exact serialized request is scanned for forbidden terms before transmission;
- its own experiment id, confirmation phrase, authorisation (bound to dataset digest, model, payload hashes,
  request count, output limit and ceiling), consumed marker and new durable ledger; an authorisation for the
  two-request mode can never authorise it (and vice versa);
- worst-case reservation at PAID prices before transmission, even on the free tier.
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
from mailflow_benchmark.gemini.execution import ExecutionBoundaryError  # noqa: E402
from mailflow_benchmark.gemini.harness import VARIANTS_DIR, gate, load_contract, run_benchmark  # noqa: E402
from mailflow_benchmark.gemini.adapter import LiveCallsDisabled  # noqa: E402
from mailflow_benchmark.gemini.budget import BudgetError  # noqa: E402
from mailflow_benchmark.synthetic_boundary import RegistryError, SyntheticRegistry, UnregisteredDatasetError  # noqa: E402
sys.path.insert(0, str(ROOT / "tools"))
import build_compat_synthetic as compat  # noqa: E402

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


# The compact payload of the two-request mode names terms whose confidentiality is pending an owner decision
# (HIFAD, Amane Auto Express; canonical ids embedding portal/procedure names). Fail closed until recorded.
COMPACT_PAYLOAD_OWNER_APPROVED = False

# ---- one-request free-tier compatibility mode (separately pinned) ---------------------------------------
# Successor of the consumed P45-FREE-TIER-ONE-REQUEST experiment (HTTP 400 "too many states"): same request
# policy, but the LIGHTWEIGHT provider schema is used everywhere (bound hash, body, scan, bound, reservation,
# transmission) and the response is mapped to the canonical contract before full local validation.
ONE_PLAN = ROOT / "benchmarks/prompts/phase4_5/experiments/stage1_one_request_free_tier_light.json"
ONE_EXPERIMENT_ID = "P45-FREE-TIER-ONE-REQUEST-LIGHT"
ONE_MODE = "free_tier_one_request_compat_light"
ONE_CONFIRMATION = "RUN P45-FREE-TIER-ONE-REQUEST-LIGHT: ONE REQUEST TO gemini-3.5-flash-lite"
ONE_PROVIDER_SCHEMA = "output_schema.light.gemini.json"
ONE_MODEL = "gemini-3.5-flash-lite"
ONE_CEILING_USD = 0.05
ONE_MAX_HTTP_ATTEMPTS = 1
COMPAT_DIR = ROOT / "benchmarks/prompts/compat_synthetic"
ONE_PINNED_FILES = {
    "synthetic_compat.system.md": "6d3fb6dbd4703f3d87c3c8382a29fa348d0889d2a1641db2d37908845091f8ba",
    ONE_PROVIDER_SCHEMA: "cc5f64fc2fff1ad906813b02a198cf8a126fcf86d4e98611c75eb27b21d1ef22",
    "user_template.txt": "b1cf0b72b1d2de8538474f4df41756541b1e8a4066db4ba02b168ca04ae0f664",
    "contract_schema.json": "fef1b38542bce20a665de80bd182f132952c86bcf89febff4a160ef7dbc06c31",
    "sub_parent.json": "92050ef0a74a265398037bca4b41e04e95259e6c452f87725d274ba50e4898ff",
}
ONE_PINNED_CONFIG = {"experiment_id": "F1-LITE-LIGHT", "model": ONE_MODEL, "prompt_variant": "synthetic_compat",
                     "thinking_level": "minimal", "max_output_tokens": 4096, "timeout_seconds": 60, "max_retries": 0,
                     "backoff_seconds": 0.0, "repeats": 1, "escalation_model": None,
                     "escalation_thinking_level": None, "escalation_triggers": [], "price_date": "2027-01-01"}
ONE_BINDING = {  # every value an authorisation for this mode must repeat exactly
    "mode": ONE_MODE, "model": ONE_MODEL, "max_requests": 1, "max_output_tokens": 4096,
    "dataset_sha256": "81fa74c3a685ccc35b19d9a470a87ee5ed4de69dba922377128a28293753cac4",
    "system_sha256": ONE_PINNED_FILES["synthetic_compat.system.md"],
    "schema_file": ONE_PROVIDER_SCHEMA,
    "schema_sha256": ONE_PINNED_FILES[ONE_PROVIDER_SCHEMA],
    "user_template_sha256": ONE_PINNED_FILES["user_template.txt"],
    "contract_schema_sha256": ONE_PINNED_FILES["contract_schema.json"],
    "ceiling_usd": ONE_CEILING_USD,
}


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


def _texts(case: dict, config: ExperimentConfig, variants_dir: Path,
           schema_file: str = "output_schema.gemini.json") -> tuple[str, str | None, str]:
    template = (variants_dir / "user_template.txt").read_text(encoding="utf-8").rstrip("\n")
    system = (variants_dir / f"{config.prompt_variant}.system.md").read_text(encoding="utf-8")
    schema = (variants_dir / schema_file).read_text(encoding="utf-8")
    user, _, _ = gate(case["case_id"], case["input"], template)
    return system, user, schema


def worst_case_plan_usd(case: dict, configs: list[ExperimentConfig], variants_dir: Path = VARIANTS_DIR,
                        schema_file: str = "output_schema.gemini.json") -> list[float]:
    out = []
    for c in configs:
        system, user, schema = _texts(case, c, variants_dir, schema_file)
        if user is None:
            raise SmokeRefused("Smoke case is held by screening")
        out.append(worst_case_cost_usd(c.model, input_upper_bound(system=system, user=user, schema_json=schema),
                                       c.max_output_tokens))
    return out


def evaluate(result: dict, case: dict, config: ExperimentConfig, variants_dir: Path = VARIANTS_DIR,
             schema_file: str = "output_schema.gemini.json") -> dict:
    """Content-free verification of one smoke request."""
    record = result["records"][0]
    call = record["calls"][0] if record["calls"] else None
    system, user, schema = _texts(case, config, variants_dir, schema_file)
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
            "provider_error_code": call.get("provider_error_code") if call else None,
            "provider_error_message": call.get("provider_error_message") if call else None,
            "status": record["final_status"], "attempts": call["attempts"] if call else 0,
            "input_upper_bound_tokens": bound, "usage": {k: v for k, v in usage.items() if k != "_reported"},
            "usage_fields_reported": sorted(reported),
            "estimated_cost_usd": call["cost_usd_estimated"] if call else None,
            "reserved_usd": call["budget_reserved_usd"] if call else None,
            "charged_usd": call["budget_charged_usd"] if call else None,
            "latency_seconds": call["latency_seconds"] if call else None,
            "violations": len(record["violations"]), "checks": checks, "passed": all(checks.values())}


def run_smoke(client: GeminiInteractionsClient, dataset, configs: list[ExperimentConfig],
              variants_dir: Path = VARIANTS_DIR, contract: dict | None = None,
              provider_schema_file: str = "output_schema.gemini.json") -> dict:
    """Run the requests in order; stop at the FIRST failed compatibility check (no retry, no fallback)."""
    budget = client.budget
    if budget is None:
        raise SmokeRefused("The smoke test always runs with a budget attached to the client")
    case = dataset.cases()[0]
    outcomes, stopped = [], None
    for config in configs:
        result = run_benchmark(config, dataset, client, variants_dir=variants_dir, contract=contract,
                               provider_schema_file=provider_schema_file)
        outcome = evaluate(result, case, config, variants_dir, provider_schema_file)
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
    if not COMPACT_PAYLOAD_OWNER_APPROVED:
        raise SmokeRefused("Two-request mode sends the compact payload, whose named terms await an owner "
                           "confidentiality decision; use the one-request synthetic mode or record the decision")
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


# ---- one-request free-tier compatibility mode ----------------------------------------------------------------
def load_one_plan(path: Path | None = None) -> tuple[dict, ExperimentConfig]:
    path = path or ONE_PLAN
    plan = json.loads(path.read_text(encoding="utf-8"))
    configs = ExperimentConfig.from_file(path)
    if len(configs) != 1 or [c.to_dict() for c in configs] != [ONE_PINNED_CONFIG]:
        raise SmokeRefused("One-request plan differs from the reviewed configuration")
    if (plan.get("experiment_id") != ONE_EXPERIMENT_ID or plan.get("mode") != ONE_MODE
            or plan.get("reservation_ceiling_usd") != ONE_CEILING_USD or plan.get("max_http_attempts") != 1):
        raise SmokeRefused("One-request plan identity, ceiling or attempt cap differs from the reviewed values")
    return plan, configs[0]


def one_request_body(dataset, config: ExperimentConfig, variants_dir: Path | None = None) -> dict:
    """The exact body the client would serialise for the single case (used for the pre-send scan)."""
    variants_dir = variants_dir or COMPAT_DIR
    case = dataset.cases()[0]
    system, user, _ = _texts(case, config, variants_dir, ONE_PROVIDER_SCHEMA)
    if user is None:
        raise SmokeRefused("Smoke case is held by screening")
    schema = json.loads((variants_dir / ONE_PROVIDER_SCHEMA).read_text(encoding="utf-8"))
    return build_request(config.model, system, user, schema, config.thinking_level, config.max_output_tokens)


def payload_findings(body: dict) -> dict[str, list[str]]:
    """Forbidden-term labels found in each part of a serialized request (labels only, never raw terms)."""
    return compat.scan({"system_instruction": body["system_instruction"], "input": body["input"],
                        "schema": json.dumps(body["response_format"]["schema"], ensure_ascii=False),
                        "metadata": json.dumps({k: v for k, v in body.items()
                                                if k not in ("system_instruction", "input", "response_format")})})


def preflight_one(authorization_path: Path, ledger_path: Path, confirmation: str):
    """All side-effect-free checks of the one-request mode, in order; raises on the first failure."""
    if confirmation != ONE_CONFIRMATION:
        raise SmokeRefused("Operator confirmation phrase is missing or different")
    _, config = load_one_plan()
    if request_policy_violations([config]):
        raise SmokeRefused("Request policy differs from the reviewed policy")
    for name, digest in ONE_PINNED_FILES.items():
        if _sha(COMPAT_DIR / name) != digest:
            raise SmokeRefused("Synthetic prompt, schema, template or contract differs from the reviewed files")
    if _sha(SMOKE_DATASET) != SMOKE_SHA256:
        raise SmokeRefused("Smoke dataset bytes differ from the reviewed digest")
    ledger = Path(ledger_path)
    if not ledger.is_absolute():
        raise SmokeRefused("Ledger path must be absolute")
    resolved = ledger.resolve()
    if any(resolved == r or r in resolved.parents for r in forbidden_ledger_roots()):
        raise SmokeRefused("Ledger must be outside temporary or automatically cleaned directories")
    if ledger.exists() or ledger.with_name(ledger.name + ".lock").exists():
        raise SmokeRefused("Ledger or lock already exists: manual reconciliation required; never resume or recreate")
    marker = Path(authorization_path).with_name(Path(authorization_path).name + ".consumed")
    if marker.exists():
        raise SmokeRefused("This authorisation was already used: manual reconciliation and a new authorisation required")
    try:
        raw = json.loads(Path(authorization_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise SmokeRefused("Authorisation file is missing or malformed") from None
    auth = LiveAuthorization.from_file(authorization_path)
    if (not isinstance(raw, dict) or raw.get("binding") != ONE_BINDING or auth.experiment_id != ONE_EXPERIMENT_ID
            or auth.ceiling_usd != ONE_CEILING_USD or auth.dataset_sha256 != SMOKE_SHA256
            or list(auth.allowed_models) != [ONE_MODEL]):
        raise SmokeRefused("Authorisation is not bound to this exact one-request experiment")
    canonical = SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH)
    dataset = verify_dataset(SMOKE_DATASET, SMOKE_KIND, canonical)
    if dataset.sha256 != SMOKE_SHA256 or len(dataset.case_ids) != 1:
        raise SmokeRefused("Verified smoke dataset differs from the reviewed dataset")
    body = one_request_body(dataset, config)  # also refuses a held case
    if any(payload_findings(body).values()):
        raise SmokeRefused("The exact outbound request contains a forbidden or pending-confidentiality term")
    if sum(worst_case_plan_usd(dataset.cases()[0], [config], COMPAT_DIR, ONE_PROVIDER_SCHEMA)) > ONE_CEILING_USD:
        raise SmokeRefused("Worst-case reservation exceeds the ceiling")
    if not os.environ.get("GEMINI_API_KEY"):
        raise SmokeRefused("GEMINI_API_KEY is not set in the operator's environment")
    return auth, config, dataset, marker


def run_live_one_request(authorization_path: Path, ledger_path: Path, confirmation: str,
                         report_path: Path | None = None) -> dict:
    auth, config, dataset, marker = preflight_one(authorization_path, ledger_path, confirmation)
    report_path = Path(report_path) if report_path else Path(ledger_path).with_name("ONE_REQUEST_LIVE_REPORT.json")
    if report_path.exists():
        raise SmokeRefused("Report file already exists")
    fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)  # the authorisation is consumed from here on
    os.write(fd, json.dumps({"experiment_id": auth.experiment_id, "mode": ONE_MODE,
                             "ledger": str(Path(ledger_path).resolve()),
                             "authorisation_reference": auth.authorisation_reference}).encode("utf-8"))
    os.close(fd)
    budget = ExperimentBudget.for_authorisation(auth, Path(ledger_path), mode="new")
    client = None
    try:
        grant = authorise_live(auth, dataset, [config], budget, max_attempts=ONE_MAX_HTTP_ATTEMPTS)
        client = GeminiInteractionsClient(live_grant=grant)
        report = run_smoke(client, dataset, [config], COMPAT_DIR, load_contract(COMPAT_DIR), ONE_PROVIDER_SCHEMA)
        report.update(stage="1-free-tier-one-request", mode="live", dataset_sha256=dataset.sha256,
                      experiment_id=auth.experiment_id, authorisation_reference=auth.authorisation_reference)
        fd = os.open(report_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        os.close(fd)
        return report
    finally:
        if client is not None:
            client.close()
        budget.close()


def synthetic_expected(expected: dict) -> dict:
    """Translate the smoke case's canonical expected output to neutral ids (mock responses only; never sent)."""
    mapping, _ = compat.neutral_mapping()
    out = json.loads(json.dumps(expected))
    out["schema_version"] = mapping[out["schema_version"]]
    out["primary_category_id"] = mapping[out["primary_category_id"]]
    out["category_ids"] = [mapping[x] for x in out["category_ids"]]
    out["subcategory_ids"] = [mapping[x] for x in out["subcategory_ids"]]
    for a in out["attachments"]:
        a["document_type_candidate"] = mapping[a["document_type_candidate"]]
    return out


def light_response(expected: dict) -> dict:
    """What a correct response to the lightweight schema looks like: neutral ids, no schema_version."""
    out = synthetic_expected(expected)
    out.pop("schema_version", None)
    return out


def mock_run_one_request(workdir: Path, respond=None, dataset=None,
                         ceiling: float | None = None) -> tuple[dict, list[dict]]:
    """Offline run of the exact one-request mode. Returns the report and every request the mock received
    (URL, header NAMES, parsed body). ``respond``/``dataset`` exist for failure and held-case tests."""
    _, config = load_one_plan()
    if dataset is None:
        dataset = verify_dataset(SMOKE_DATASET, SMOKE_KIND, SyntheticRegistry.load(synthetic_boundary.REGISTRY_PATH))
    usage = {"total_input_tokens": 6_500, "total_output_tokens": 900, "total_thought_tokens": 120, "total_tokens": 7_520}
    if respond is None:
        case = dataset.cases()[0]
        canned = light_response(case["expected"]) if "expected" in case else {}
        respond = lambda r: httpx.Response(200, json={  # noqa: E731
            "id": "mock-interaction", "status": "completed", "usage": usage,
            "steps": [{"type": "model_output", "content": [{"type": "text", "text": json.dumps(canned)}]}]})
    captured: list[dict] = []

    def handle(request: httpx.Request) -> httpx.Response:
        captured.append({"method": request.method, "url": str(request.url), "header_names": sorted(request.headers.keys()),
                         "body": json.loads(request.content)})
        return respond(request)

    os.environ.setdefault(MOCK_KEY_ENV, "mock-not-a-key")
    ticks = iter(x * 0.25 for x in range(1000))
    with ExperimentBudget(ONE_EXPERIMENT_ID, ceiling or ONE_CEILING_USD, workdir / "one_request_ledger.jsonl",
                          clock=lambda: "mock-time", mode="new") as budget:
        client = GeminiInteractionsClient(transport=httpx.MockTransport(handle), budget=budget,
                                          api_key_env=MOCK_KEY_ENV, clock=lambda: next(ticks), sleep=lambda s: None)
        report = run_smoke(client, dataset, [config], COMPAT_DIR, load_contract(COMPAT_DIR), ONE_PROVIDER_SCHEMA)
    report.update(stage="1-free-tier-one-request", mode="mock (no network)", dataset_sha256=dataset.sha256,
                  request_policy_violations=request_policy_violations([config]))
    return report, captured


def _safe_error(exc: BaseException) -> str:
    """Our own exception messages are content-free; any other exception is reported by class name only."""
    if isinstance(exc, (SmokeRefused, BudgetError, ExecutionBoundaryError, UnregisteredDatasetError,
                        RegistryError, LiveCallsDisabled)) and type(exc).__module__.startswith(
            ("mailflow_benchmark", "__main__", "run_gemini_smoke")):
        return f"{type(exc).__name__}: {exc}"
    return f"{type(exc).__name__} (details withheld)"


ONE_REPORT_DIR = ROOT / "benchmarks/reports/free_tier_one_request_light"  # the consumed run's files stay as they are


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mock", action="store_true", help="offline mocked run")
    mode.add_argument("--live", action="store_true", help="constrained live run (needs every pinned condition)")
    mode.add_argument("--mock-one-request", action="store_true", help="offline mocked ONE-request free-tier mode")
    mode.add_argument("--live-one-request", action="store_true",
                      help="constrained live ONE-request free-tier mode (needs every pinned condition)")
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
    if args.mock_one_request:
        with tempfile.TemporaryDirectory() as tmp:
            report, captured = mock_run_one_request(Path(tmp))
        outbound = {"note": "Exact request received by the mock transport (no network). Header values omitted.",
                    "requests": captured, "findings": [payload_findings(c["body"]) for c in captured]}
        if args.write:
            ONE_REPORT_DIR.mkdir(parents=True, exist_ok=True)
            (ONE_REPORT_DIR / "MOCK_REPORT.json").write_bytes(
                (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            (ONE_REPORT_DIR / "OUTBOUND_REQUEST_MOCK.json").write_bytes(
                (json.dumps(outbound, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        print(json.dumps(report, ensure_ascii=False, indent=2))
        clean = not any(v for f in outbound["findings"] for v in f.values())
        return 0 if report["all_passed"] and len(captured) == 1 and clean else 1
    if args.live or args.live_one_request:
        if not args.authorization or not args.ledger:
            parser.error("live modes need --authorization and --ledger")
        try:
            runner = run_live_one_request if args.live_one_request else run_live_smoke
            report = runner(args.authorization, args.ledger, args.confirm, args.report)
        except Exception as exc:  # content-free: our own messages only, other exceptions by class name
            print(f"REFUSED/STOPPED: {_safe_error(exc)}")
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
