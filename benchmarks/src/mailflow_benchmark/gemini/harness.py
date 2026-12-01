"""Gemini benchmark harness (offline with a mock transport; live only through a LiveGrant).

Pipeline per case: verified dataset (``execution.verify_dataset``, entry point ``gemini_harness``) →
existing MailFlow screening primitives (screen + outbound scan + second screen; held cases make NO
call) → prompt variant from benchmarks/prompts/phase4_5 → budget reservation for every attempt →
call → schema + output-contract validation → optional single escalation (from observable runtime
signals only, never from labels) → content-free record with usage, estimated cost, budget charge,
latency and correlation ID.

Phase 4.5.1 boundary (see execution.py):
- A live client (constructed only from a LiveGrant) runs only a ``VerifiedDataset`` whose digest is the
  granted one, only granted models, and only with the granted shared ``ExperimentBudget``.
- Arbitrary case lists and test-fixture datasets run only with a mock transport.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from ..output_contract import output_violations, provider_to_canonical
from ..security_candidate import BLOCKING_RULES, scan_outbound_text, screen_authentication
from ..synthetic_boundary import SyntheticRegistry
from .adapter import GeminiInteractionsClient, ModelCall
from .budget import ExperimentBudget
from .config import ExperimentConfig
from .execution import (ENTRY_POINT, ExecutionBoundaryError, VerifiedDataset, config_models, recheck_live,
                        verify_dataset)
from .pricing import call_cost_usd

ROOT = Path(__file__).resolve().parents[4]
VARIANTS_DIR = ROOT / "benchmarks" / "prompts" / "phase4_5"
FULL_SCHEMA = ROOT / "workspace-studio" / "OUTPUT_SCHEMA.json"
__all__ = ["ENTRY_POINT", "load_cases", "gate", "run_benchmark", "run_experiment"]


def load_cases(path: Path, kind: str, registry: SyntheticRegistry | None = None) -> list[dict]:
    """Offline convenience: the verified cases as a plain list (usable with a mock transport only)."""
    return verify_dataset(path, kind, registry).cases()


def gate(case_id: str, inp: dict, template: str) -> tuple[str | None, dict | None, list[str]]:
    """Return (user_text, screened_input, rules). user_text is None when the case is held."""
    names = [a["name"] for a in inp["attachments"]]
    email = {"sender": inp["sender"], "subject": inp["subject"], "body": inp["current_body"],
             "quoted_history": inp["quoted_history"], "attachment_name": " ; ".join(names)}
    screen = screen_authentication(email)
    if screen.route not in ("pass", "redact"):
        return None, None, list(screen.matched_rules)
    if screen.email["attachment_name"] != email["attachment_name"]:
        return None, None, ["attachment_name_redacted_hold"]
    screened = {"message_ref": case_id, "security_screen_status": "REDACTED" if screen.route == "redact" else "PASS",
                "sender": screen.email["sender"], "subject": screen.email["subject"],
                "current_body": screen.email["body"], "quoted_history": screen.email["quoted_history"],
                "attachments": inp["attachments"]}
    user = template.format(email_json=json.dumps(screened, ensure_ascii=False))
    second = screen_authentication(screen.email)
    findings = scan_outbound_text(user)
    if findings or second.redaction_count or BLOCKING_RULES & set(second.matched_rules):
        return None, None, ["outbound_verification_failed"]
    return user, screened, list(screen.matched_rules)


def _triggered(config: ExperimentConfig, call: ModelCall, violations: list[str]) -> bool:
    """Escalation decision from observable runtime signals of the first call only (never from labels)."""
    if call.parsed is None:
        return "invalid_output" in config.escalation_triggers
    reasons = set(call.parsed.get("review_reasons", []))
    checks = {"contract_violation": bool(violations), "uncertain_category": "UNCERTAIN_CATEGORY" in reasons,
              "ambiguous_request": "AMBIGUOUS_REQUEST" in reasons, "missing_context": "MISSING_CONTEXT" in reasons,
              "action_unknown": call.parsed.get("business_action_required") is None}
    return any(checks[t] for t in config.escalation_triggers if t in checks)


def _check_boundary(config: ExperimentConfig, dataset, client: GeminiInteractionsClient,
                    budget: ExperimentBudget | None) -> list[dict]:
    if budget is not None and budget is not client.budget:
        raise ExecutionBoundaryError("The budget must be the one the client charges (grant or offline budget)")
    if client.live:
        grant = client.grant
        if not isinstance(dataset, VerifiedDataset):
            raise ExecutionBoundaryError("Live execution requires a VerifiedDataset")
        if not config_models([config]) <= grant.models:
            raise ExecutionBoundaryError("Configuration uses a model outside the grant")
        return recheck_live(grant, dataset)  # canonical registry + digest, immediately before execution
    if isinstance(dataset, VerifiedDataset):
        return dataset.cases()
    if not isinstance(dataset, list):
        raise ExecutionBoundaryError("Cases must be a VerifiedDataset or, offline only, a list")
    return dataset


def load_contract(contract_dir: Path) -> dict:
    """Local contract of a synthetic payload: its neutral full schema and subcategory → category map."""
    return {"full_schema": json.loads((contract_dir / "contract_schema.json").read_text(encoding="utf-8")),
            "sub_parent": json.loads((contract_dir / "sub_parent.json").read_text(encoding="utf-8"))}


LIGHT_SCHEMA_FILE = "output_schema.light.gemini.json"
# Stage 2 stop policy ("eval"): halt the whole run on these provider answers; anything else that is a model or
# classification result is recorded and scored, never a reason to stop.
STOP_HTTP_STATUSES = {400: "provider_request_or_schema_rejected", 401: "authentication_failure",
                      403: "permission_failure", 429: "rate_limited"}
EXECUTION_FAILURES = frozenset({"http_error", "timeout", "unexpected", "model_failed"})


def run_benchmark(config: ExperimentConfig, dataset, client: GeminiInteractionsClient, *,
                  budget: ExperimentBudget | None = None, variants_dir: Path = VARIANTS_DIR,
                  contract: dict | None = None, provider_schema_file: str = "output_schema.gemini.json",
                  response_transform=None, min_interval_seconds: float = 0.0, stop_policy: str | None = None,
                  pace_clock=time.monotonic, pace_sleep=time.sleep, validator=None,
                  case_ids: tuple[str, ...] | None = None) -> dict:
    """Run one configuration. ``dataset``: VerifiedDataset (required live) or a case list (mock only).

    Spending is charged by the client itself (live: the grant's budget; offline: the budget given to the
    mock client). ``budget``, if passed, must be that same object; it is never a way to supply a budget.
    """
    cases = _check_boundary(config, dataset, client, budget)
    if case_ids is not None:  # pinned subset of an already verified dataset (no new registration)
        known = {c["case_id"] for c in cases}
        if not case_ids or not set(case_ids) <= known or len(set(case_ids)) != len(case_ids):
            raise ExecutionBoundaryError("Case subset is empty, duplicated or not in the verified dataset")
        cases = [c for c in cases if c["case_id"] in set(case_ids)]
    budget = client.budget
    system = (variants_dir / f"{config.prompt_variant}.system.md").read_text(encoding="utf-8")
    template = (variants_dir / "user_template.txt").read_text(encoding="utf-8").rstrip("\n")
    schema_text = (variants_dir / provider_schema_file).read_text(encoding="utf-8")
    api_schema = json.loads(schema_text)
    light = provider_schema_file == LIGHT_SCHEMA_FILE  # response must be mapped to the canonical contract
    if contract is None:  # canonical MailFlow contract (default, unchanged)
        full_schema = json.loads(FULL_SCHEMA.read_text(encoding="utf-8"))
        tax = json.loads((ROOT / "knowledge-base/taxonomy.json").read_text(encoding="utf-8"))
        sub_parent = {s["id"]: c["id"] for c in tax["categories"] for s in c["subcategories"]}
    else:  # explicit local contract of a synthetic payload (one-request compatibility test)
        full_schema, sub_parent = contract["full_schema"], contract["sub_parent"]
    config_hash = config.config_hash()
    records, stopped = [], False
    stop_reason: str | None = None
    last_start: float | None = None
    consecutive_failures = 0

    def one_call(model, level, user, call_id):
        return client.call(request_id=call_id, model=model, system=system, user=user, schema=api_schema,
                           thinking_level=level, max_output_tokens=config.max_output_tokens,
                           timeout_seconds=config.timeout_seconds, max_retries=config.max_retries,
                           backoff_seconds=config.backoff_seconds)

    for case in cases:
        for repeat in range(1, config.repeats + 1):
            request_id = hashlib.sha256(f"{config_hash}|{case['case_id']}|{repeat}".encode()).hexdigest()[:24]
            record = {"case_id": case["case_id"], "repeat": repeat, "request_id": request_id, "calls": [],
                      "final_status": None, "final_output": None, "violations": []}
            if stopped:
                record["final_status"] = "not_run_stopped" if stop_reason and stop_reason != "budget" else "not_run_budget"
                records.append(record)
                continue
            user, screened, rules = gate(case["case_id"], case["input"], template)
            if user is None:
                record.update(final_status="held_by_screen", screen_rules=rules)
                records.append(record)
                continue
            plan = [(config.model, config.thinking_level)]
            call: ModelCall | None = None
            violations: list[str] = []
            for index in range(2):
                if index == 1:
                    if call is None or not config.escalation_model or not _triggered(config, call, violations):
                        break
                    plan.append((config.escalation_model, config.escalation_thinking_level))
                model, level = plan[index]
                if min_interval_seconds > 0:  # sequential pacing between request starts (rate limits)
                    if last_start is not None:
                        wait = last_start + min_interval_seconds - pace_clock()
                        if wait > 0:
                            pace_sleep(wait)
                    last_start = pace_clock()
                call = one_call(model, level, user, f"{request_id}-{index}")
                if response_transform is not None and call.parsed is not None:
                    call.parsed = response_transform(call.parsed)  # e.g. fictional -> canonical ids (local only)
                if light and call.parsed is not None:
                    call.parsed = provider_to_canonical(call.parsed, _contract_version(full_schema))
                if call.status in ("not_run_budget", "not_run_attempt_limit"):
                    stopped, stop_reason = True, "budget"
                    if index == 0:
                        record["final_status"] = call.status
                    call = None
                    break
                reported = call.usage.get("_reported", []) if call.usage else []
                estimated = (call_cost_usd(model, config.price_date,
                                           **{k: call.usage[k] for k in ("input_tokens", "output_tokens",
                                                                         "thought_tokens", "cached_tokens")})
                             if {"input_tokens", "output_tokens", "thought_tokens"} <= set(reported) else None)
                soft: list[str] = []
                if call.parsed is None:
                    violations = []
                elif validator is not None:  # pluggable contract (e.g. MailFlow V1): (hard violations, soft findings)
                    violations, soft = validator(case["case_id"], screened, call.parsed)
                else:
                    violations = output_violations(case["case_id"], screened, call.parsed, full_schema, sub_parent)
                record["calls"].append({
                    "model": model, "thinking_level": level, "status": call.status, "attempts": call.attempts,
                    "http_status": call.http_status, "latency_seconds": round(call.latency_seconds, 4),
                    "usage": {k: v for k, v in call.usage.items()} if call.usage else {},
                    "cost_usd_estimated": round(estimated, 8) if estimated is not None else None,
                    "budget_reserved_usd": round(call.reserved_usd, 8) if call.reserved_usd is not None else None,
                    "budget_charged_usd": round(call.charged_usd, 8) if call.charged_usd is not None else None,
                    "budget_reconciled": list(call.reconciled) if call.reserved_usd is not None else None,
                    "interaction_id_present": call.interaction_id is not None,
                    "provider_error_code": call.provider_error_code,
                    "provider_error_message": call.provider_error_message,
                    "violation_count": len(violations), "soft_finding_count": len(soft), "escalated": index == 1})
                record["soft_findings"] = soft
                if call.parsed is None:
                    record.update(final_status=call.status, final_output=None, violations=[])
                else:
                    record.update(final_status="valid" if not violations else "contract_violation",
                                  final_output=call.parsed, violations=violations)
                if call.budget_refused or call.attempt_limited or (budget is not None and budget.halted):
                    stopped, stop_reason = True, "budget"
                    break
                if stop_policy == "eval":
                    if call.http_status in STOP_HTTP_STATUSES:
                        stopped, stop_reason = True, STOP_HTTP_STATUSES[call.http_status]
                    elif call.status in EXECUTION_FAILURES:
                        consecutive_failures += 1
                        if consecutive_failures >= 3:
                            stopped, stop_reason = True, "three_consecutive_execution_failures"
                    else:
                        consecutive_failures = 0
                    if stopped:
                        break
            records.append(record)
    return {"config": config.to_dict(), "config_hash": config_hash,
            "system_prompt_sha256": hashlib.sha256(system.encode("utf-8")).hexdigest(),
            "dataset_sha256": dataset.sha256 if isinstance(dataset, VerifiedDataset) else None,
            "estimated_cost_usd": round(sum(c["cost_usd_estimated"] or 0.0 for r in records for c in r["calls"]), 8),
            "budget_charged_usd": round(sum(c["budget_charged_usd"] or 0.0 for r in records for c in r["calls"]), 8),
            "stopped_on_budget": stopped, "stop_reason": stop_reason,
            "budget_halted": budget.halted if budget is not None else None,
            "records": records}


ESCALATION_SIGNALS = ("invalid_output", "contract_violation", "uncertain_category", "ambiguous_request",
                      "missing_context", "action_unknown")


def simulate_escalation(primary: dict, fallback: dict, triggers: tuple[str, ...] = ESCALATION_SIGNALS) -> dict:
    """Stage 4 (offline, no request): use the fallback record wherever the PRIMARY record shows a trigger.

    Triggers are computed only from the primary run's observable output (status, contract violations, its own
    review reasons and action value), never from expected labels.
    """
    if not set(triggers) <= set(ESCALATION_SIGNALS):
        raise ValueError("Unknown escalation trigger")
    back = {(r["case_id"], r["repeat"]): r for r in fallback["records"]}
    records, escalated = [], 0
    for r in primary["records"]:
        out = r["final_output"]
        reasons = set((out or {}).get("review_reasons", []))
        fired = {"invalid_output": r["final_status"] not in ("valid", "contract_violation", "held_by_screen"),
                 "contract_violation": r["final_status"] == "contract_violation",
                 "uncertain_category": "UNCERTAIN_CATEGORY" in reasons,
                 "ambiguous_request": "AMBIGUOUS_REQUEST" in reasons,
                 "missing_context": "MISSING_CONTEXT" in reasons,
                 "action_unknown": out is not None and out.get("business_action_required") is None}
        use_back = r["final_status"] != "held_by_screen" and any(fired[t] for t in triggers)
        alt = back.get((r["case_id"], r["repeat"]))
        if use_back and alt is not None:
            escalated += 1
            records.append({**alt, "calls": r["calls"] + [{**c, "escalated": True} for c in alt["calls"]]})
        else:
            records.append(r)
    return {"config": {"simulated_escalation": True, "primary": primary["config"]["experiment_id"],
                       "fallback": fallback["config"]["experiment_id"], "triggers": list(triggers)},
            "escalated_records": escalated, "records": records}


def _contract_version(full_schema: dict) -> str:
    version = full_schema["properties"]["schema_version"]
    return version["const"] if "const" in version else version["enum"][0]


def run_experiment(configs: list[ExperimentConfig], dataset, client: GeminiInteractionsClient, *,
                   budget: ExperimentBudget | None, variants_dir: Path = VARIANTS_DIR) -> list[dict]:
    """Several configurations against ONE shared budget; stops at the first budget refusal or halt."""
    results = []
    for config in configs:
        results.append(run_benchmark(config, dataset, client, budget=budget, variants_dir=variants_dir))
        if results[-1]["stopped_on_budget"]:
            break
    return results
