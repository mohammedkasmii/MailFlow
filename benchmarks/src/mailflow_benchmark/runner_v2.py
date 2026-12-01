"""Checkpointed sequential variant runner; original V1 runner remains available."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from pydantic import ValidationError
from .catalog import Catalog
from .config import Settings
from .context import preflight, postflight
from .dataset import Case, DatasetValidationError, load_dataset, parse_dataset_json, validate_cases
from .extraction import ReferenceExtractor
from .guardrails import evaluate_priority
from .ollama import OllamaClient, OllamaError
from .prompt import prompt_template_hash, sha256_text
from .schemas import validate_grounding
from .security import screen_security_notification
from .request_gate import gate_request, malformed_fields
from .security_candidate import bypass_prediction
from .synthetic_boundary import SyntheticRegistry
from .review_policy import decide_review
from .variants import VARIANTS, application_projection, inference_model, prompt_for, prompt_hash, rules_hash

SMOKE_IDS = ("DEV-001", "DEV-009", "DEV-018")
WARMUP_EMAIL = {"sender": "test@exemple.invalid", "subject": "Notification de chargement synthétique",
                "body": "Message de test pour mesurer le chargement; aucune action demandée.",
                "quoted_history": "", "attachment_name": ""}


def _challenge(path: Path, catalog: Catalog, raw: bytes | None = None) -> tuple[list[Case], str]:
    raw = path.read_bytes() if raw is None else raw
    parsed = parse_dataset_json(raw)
    if parsed.get("provenance") != "Original synthetic development challenge; provisional":
        raise DatasetValidationError("Invalid challenge provenance")
    cases = validate_cases(parsed.get("cases"))
    if not cases or any(x.split != "development" or x.expected.primary_category_id not in x.expected.category_ids or
                        not set(x.expected.category_ids) <= set(catalog.category_ids) or x.expected.priority not in catalog.priority_ids for x in cases):
        raise DatasetValidationError("Invalid challenge annotations")
    if len({x.id for x in cases}) != len(cases):
        raise DatasetValidationError("Duplicate challenge ID")
    return cases, hashlib.sha256(raw).hexdigest()


def _timing(response: dict, resident_before: bool | None = None) -> dict:
    load = response.get("load_duration", 0) / 1e9
    return {"client_latency_seconds": response.get("client_latency_seconds"),
            "server_total_seconds": response.get("total_duration", 0) / 1e9,
            "load_seconds": load, "load_confirmed_cold": resident_before is False and load >= 1,
            "resident_before": resident_before, "reload_observed": load >= 1,
            "prompt_tokens": response.get("prompt_eval_count"),
            "generation_tokens": response.get("eval_count"),
            "generation_seconds": response.get("eval_duration", 0) / 1e9,
            "retry_count": response.get("_retry_count", 0),
            "done_reason": response.get("done_reason")}


def _write_checkpoint(path: Path | None, data: dict) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def run_variant(mode: str, settings: Settings, variant: str, *, transport: str = "generate",
                dataset_kind: str = "original", client=None, checkpoint: Path | None = None,
                resume: bool = False, candidate_phase31: bool = False,
                registry: SyntheticRegistry | None = None) -> dict[str, Any]:
    if mode not in ("smoke", "development", "benchmark") or variant not in VARIANTS:
        raise ValueError("Invalid mode or variant")
    if transport not in ("generate", "chat") or (variant == "baseline" and transport != "generate"):
        raise ValueError("Invalid transport for variant")
    if candidate_phase31 and (
        mode != "development" or variant != "simplified_schema" or transport != "chat"
        or settings.models != ("qwen2.5:14b",) or settings.repeats != 1
        or settings.retries != 0 or not settings.keep_alive.endswith("s")
        or not 0 < int(settings.keep_alive[:-1]) <= 30
    ):
        raise ValueError("Phase 3.1 is development-only, sequential Qwen 14B simplified chat")
    if dataset_kind not in ("challenge", "synthetic", "original"):
        raise ValueError("Invalid dataset kind")
    if dataset_kind != "original" and mode != "development":
        raise ValueError("Challenge dataset is development-only")
    # Phase 4.2.2: synthetic-only boundary. The exact bytes parsed below are the bytes whose
    # digest is registered; nothing is sent (no client is created) for an unregistered dataset.
    raw, _ = (registry or SyntheticRegistry.load()).read(
        settings.dataset, dataset_kind=dataset_kind,
        entry_point="runner_v2_candidate" if candidate_phase31 else "runner_v2_legacy")
    if dataset_kind in ("challenge", "synthetic"):
        cases, dataset_hash = _challenge(settings.dataset, Catalog(), raw=raw)
        reference_annotations = parse_dataset_json(raw).get("reference_annotations", {})
    else:
        cases, dataset_hash = load_dataset(settings.dataset, Catalog(), raw=raw)
        reference_annotations = {}
    selected = [x for x in cases if x.split == ("test" if mode == "benchmark" else "development")]
    if candidate_phase31 and (
        len(selected) > 70 or (dataset_kind == "synthetic" and len(selected) > 20)
    ):
        raise ValueError("Phase 3.1 development case budget exceeded")
    if mode == "smoke":
        selected = [x for x in selected if x.id in SMOKE_IDS]
    catalog = Catalog()
    schema_model = inference_model(catalog, variant)
    schema = schema_model.model_json_schema()
    schema_hash = sha256_text(json.dumps(schema, sort_keys=True, ensure_ascii=False))
    template_hash = prompt_template_hash(catalog) if variant == "baseline" else prompt_hash(catalog, variant, transport)
    metadata = {"mode": mode, "variant": variant, "transport": transport, "dataset_kind": dataset_kind,
                "dataset_hash": dataset_hash, "prompt_template_hash": template_hash, "schema_hash": schema_hash,
                "rule_config_hash": rules_hash(), "rule_config_enabled": variant == "hybrid",
                "annotation_status": "synthetic_provisional", "gpu_telemetry": "unavailable",
                "settings": {"endpoint": settings.endpoint, "context_size": settings.context_size,
                             "output_tokens": settings.output_tokens, "temperature": settings.temperature,
                             "seed": settings.seed, "keep_alive": settings.keep_alive,
                             "timeout_seconds": settings.timeout_seconds, "retries": settings.retries,
                             "repeats": settings.repeats, "models": list(settings.models)}}
    if candidate_phase31:
        metadata["candidate_phase31"] = True
    result = {**metadata, "models": []}
    if resume and checkpoint and checkpoint.exists():
        previous = json.loads(checkpoint.read_text(encoding="utf-8"))
        if any(previous.get(k) != value for k, value in metadata.items()):
            raise ValueError("Checkpoint metadata differs; refusing unsafe resume")
        result = previous
        # Keep failed attempt records while retrying only unfinished work.
        retryable = {"infrastructure_failure", "no_prediction_infrastructure_stop", "warmup_failed", "model_unavailable"}
        for saved_model in result["models"]:
            prior = [x for x in saved_model["predictions"] if x["status"] in retryable]
            if prior:
                saved_model.setdefault("prior_attempts", []).extend(prior)
                saved_model["predictions"] = [x for x in saved_model["predictions"] if x["status"] not in retryable]
    extractor = ReferenceExtractor()
    own_client = client is None
    client = client or OllamaClient(settings.endpoint, settings.timeout_seconds, settings.retries)
    try:
        available = client.models()
        stop_inference = False
        for model_name in settings.models:
            record = next((x for x in result["models"] if x["model"] == model_name), None)
            if record is None:
                record = {"model": model_name, "model_digest": available.get(model_name),
                          "status": "running", "warmups": [], "predictions": []}
                result["models"].append(record)
            elif record["model_digest"] is None and record["status"] == "model_unavailable":
                record["model_digest"] = available.get(model_name)
            elif record["model_digest"] != available.get(model_name):
                raise ValueError(f"Model digest changed during resume: {model_name}")
            scheduled = [(case, repeat) for case in selected for repeat in range(1, settings.repeats + 1)]
            done = {(x["case_id"], x["repeat"]) for x in record["predictions"]}
            pending = [(case, repeat) for case, repeat in scheduled if (case.id, repeat) not in done]
            if not pending:
                continue
            if model_name not in available:
                record["status"] = "model_unavailable"
                _fill(record, pending, "model_unavailable")
                _write_checkpoint(checkpoint, result)
                continue
            if stop_inference:
                record["status"] = "stopped_after_infrastructure_failure"
                _fill(record, pending, "no_prediction_infrastructure_stop")
                _write_checkpoint(checkpoint, result)
                continue
            system, user = prompt_for(catalog, WARMUP_EMAIL, variant, transport)
            residency = client.resident_models() if hasattr(client, "resident_models") else None
            resident_before = model_name in residency if residency is not None else None
            try:
                if candidate_phase31:
                    _phase31_residency(client, model_name)
                warmup = _call(client, model_name, system, user, schema, settings, transport)
                record["warmups"].append(_timing(warmup, resident_before))
            except OllamaError as exc:
                record.update(status="warmup_failed", error=str(exc), warmup_retry_count=exc.retry_count)
                _fill(record, pending, "warmup_failed")
                _write_checkpoint(checkpoint, result)
                stop_inference = True
                continue
            _write_checkpoint(checkpoint, result)
            for index, (case, repeat) in enumerate(pending):
                item = {"case_id": case.id, "repeat": repeat, "expected": case.expected.model_dump(),
                        "annotation_status": case.annotation_status}
                if case.id in reference_annotations:
                    item["expected_references"] = reference_annotations[case.id]
                # Phase 4.2.1: one gate (screen + outbound verification) for candidate requests.
                gated = gate_request(catalog, case.email, variant, transport) if candidate_phase31 else None
                security = gated.screen if gated else None
                malformed = malformed_fields(case.email)
                if malformed and not candidate_phase31:
                    # Legacy configurations keep their behaviour for valid data; malformed input is
                    # held with content-free diagnostics instead of being sent or echoed.
                    item.update(status="input_validation_hold", input_diagnostics=list(malformed),
                                raw_priority=None, final_priority=None, review_route="review")
                    record["predictions"].append(item)
                    _write_checkpoint(checkpoint, result)
                    continue
                safe_email = security.email if security else case.email
                if security:
                    item["security"] = {
                        "route": security.route, "matched_rules": list(security.matched_rules),
                        "reason": security.reason, "redaction_count": security.redaction_count,
                    }
                    if security.diagnostics:
                        item["security"]["diagnostics"] = list(security.diagnostics)
                bypass = bypass_prediction() if security and security.route == "bypass" else (
                    screen_security_notification(case.email) if not candidate_phase31 and variant != "baseline" else None
                )
                if security and security.route == "review":
                    item.update(status="security_review", raw_priority=None, final_priority=None,
                                review_route="review")
                elif bypass is not None:
                    item.update(status="security_bypass", prediction=bypass, raw_priority=None,
                                final_priority=bypass["priority"], review_route="automatic_security")
                else:
                    if gated:
                        system, user = gated.system, gated.user
                        if not gated.allowed:  # defensive: unreachable while the route checks hold
                            raise ValueError("Security gate did not allow this request")
                    else:
                        system, user = prompt_for(catalog, safe_email, variant, transport)
                    context = preflight(system, user, settings.context_size, settings.output_tokens)
                    item.update(prompt_hash=sha256_text((system or "") + user), context_preflight=context)
                    try:
                        if candidate_phase31:
                            _phase31_residency(client, model_name)
                        response = _call(client, model_name, system, user, schema, settings, transport)
                        item["timing"] = _timing(response)
                        item["context_postflight"] = postflight(item["timing"]["prompt_tokens"], settings.context_size, settings.output_tokens)
                        item["raw_response"] = response.get("response", "")
                        _classify(item, response, schema_model, safe_email, variant, extractor)
                    except OllamaError as exc:
                        item.update(status="infrastructure_failure", error=str(exc), retry_count=exc.retry_count)
                        stop_inference = True
                if variant == "hybrid" and item["status"] == "security_bypass":
                    item["priority_decision"] = {"original_priority": None, "final_priority": "P4",
                        "matched_rule_ids": [], "evidence": [], "route": "automatic_security"}
                elif variant == "hybrid":
                    item["priority_decision"] = evaluate_priority(case.email, item["prediction"]["priority"] if item["status"] == "valid" else None)
                    if item["status"] == "valid":
                        item["final_priority"] = item["priority_decision"]["final_priority"]
                        item["prediction"]["priority"] = item["final_priority"]
                        refs = extractor.extract(case.email)
                        item["prediction"]["extracted_references"] = refs
                        item["prediction"]["field_availability"]["extracted_references"] = "candidate_unverified"
                    else:
                        item["review_route"] = item["priority_decision"]["route"]
                        item["final_priority"] = None
                elif item["status"] != "valid" and item["status"] != "security_bypass":
                    item["review_route"] = "review"
                    item["final_priority"] = None
                else:
                    item["final_priority"] = item["prediction"]["priority"]
                if candidate_phase31:
                    item["review_decision"] = decide_review(
                        safe_email, item, security_route=security.route if security else "pass"
                    )
                    item["review_route"] = (
                        "review" if item["review_decision"]["final_requires_review"] else "automatic"
                    )
                record["predictions"].append(item)
                _write_checkpoint(checkpoint, result)
                if stop_inference:
                    _fill(record, pending[index + 1:], "no_prediction_infrastructure_stop")
                    break
            record["status"] = "stopped_after_infrastructure_failure" if stop_inference else "completed"
            _write_checkpoint(checkpoint, result)
        return result
    finally:
        if own_client:
            client.http.close()


def _call(client, model, system, user, schema, settings, transport):
    if transport == "chat":
        return client.chat(model, system or "", user, schema, settings)
    return client.generate(model, user, schema, settings)


def _phase31_residency(client, model_name: str) -> None:
    resident = client.resident_models() if hasattr(client, "resident_models") else None
    if resident is None:
        raise OllamaError("Cannot verify running models through /api/ps")
    other = resident - {model_name}
    if other:
        raise OllamaError("Another model is loaded; Phase 3.1 inference stopped")


def _fill(record: dict, pending: list, status: str):
    for case, repeat in pending:
        record["predictions"].append({"case_id": case.id, "repeat": repeat,
            "expected": case.expected.model_dump(), "annotation_status": case.annotation_status,
            "status": status, "review_route": "review", "final_priority": None})


def _classify(item: dict, response: dict, schema_model, email: dict, variant: str, extractor: ReferenceExtractor):
    if not response.get("done", False) or response.get("done_reason") == "length":
        item.update(status="truncated", error="Generation ended at token limit")
        return
    if item["context_postflight"] == "context_overflow":
        item.update(status="context_overflow", error="Observed prompt plus reserved output exceeds context")
        return
    try:
        decoded = json.loads(item["raw_response"])
        item["parsed_response"] = decoded
    except (TypeError, ValueError) as exc:
        item.update(status="invalid_json", error=str(exc))
        return
    item["raw_priority"] = decoded.get("priority") if isinstance(decoded, dict) else None
    try:
        prediction = schema_model.model_validate(decoded)
    except ValidationError as exc:
        item.update(status="schema_violation", error=str(exc))
        return
    projected = application_projection(prediction, variant)
    if variant in ("baseline", "enhanced_prompt"):
        grounding = validate_grounding(prediction, email)
        item["grounding_issues"] = grounding
        item["reference_audit"] = extractor.audit_model_references(projected["extracted_references"], email)
        if grounding:
            item.update(status="unsupported_reference" if any("reference" in x for x in grounding) else "unsupported_evidence",
                        error="; ".join(grounding))
            return
        if variant == "enhanced_prompt" and item["reference_audit"]["type_errors"]:
            rejected = item["reference_audit"]["type_errors"]
            bad = {(x["reference"]["kind"], x["reference"]["value"], x["reference"]["source"]) for x in rejected}
            projected["extracted_references"] = [x for x in projected["extracted_references"]
                if (x["kind"], x["value"], x["source"]) not in bad]
            item["rejected_references"] = rejected
    item.update(status="valid", prediction=projected)
