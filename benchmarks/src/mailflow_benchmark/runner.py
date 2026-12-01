from __future__ import annotations

import json
from typing import Any
from pydantic import ValidationError
from .catalog import Catalog
from .config import Settings
from .dataset import load_dataset
from .ollama import OllamaClient, OllamaError
from .prompt import build_prompt, preflight_prompt, prompt_template_hash, sha256_text
from .schemas import make_classification_model, validate_grounding
from .synthetic_boundary import SyntheticRegistry


def run(mode: str, settings: Settings, client: OllamaClient | None = None, *,
        registry: SyntheticRegistry | None = None) -> dict[str, Any]:
    if mode not in ("smoke", "development", "benchmark"):
        raise ValueError("Unknown mode")
    catalog = Catalog()
    # Phase 4.2.2: synthetic-only boundary before any client exists; parse the checked bytes.
    raw, _ = (registry or SyntheticRegistry.load()).read(
        settings.dataset, dataset_kind="original", entry_point="runner_v1")
    cases, dataset_hash = load_dataset(settings.dataset, catalog, raw=raw)
    split = "test" if mode == "benchmark" else "development"
    selected = [c for c in cases if c.split == split]
    if mode == "smoke":
        # Same representative cases and order for every model.
        wanted = ("DEV-001", "DEV-009", "DEV-018")
        selected = [c for c in selected if c.id in wanted]
    schema_model = make_classification_model(catalog)
    schema = schema_model.model_json_schema()
    own_client = client is None
    client = client or OllamaClient(settings.endpoint, settings.timeout_seconds, settings.retries)
    try:
        available = client.models()
        results = []
        for model in settings.models:
            digest = available.get(model)
            if model not in available:
                results.append({"model": model, "model_digest": None, "status": "model_unavailable", "predictions": []})
                continue
            record = {"model": model, "model_digest": digest, "status": "completed", "predictions": []}
            # Initial request observes model loading and is excluded from semantic metrics.
            warmup_email = {"sender": "test@exemple.invalid", "subject": "Notification de chargement synthétique",
                            "body": "Message de test pour mesurer le chargement; aucune action demandée.",
                            "quoted_history": "", "attachment_name": ""}
            warmup_prompt = build_prompt(catalog, warmup_email)
            fits, bound = preflight_prompt(warmup_prompt, settings.context_size, settings.output_tokens)
            if not fits:
                record.update(status="prompt_overflow", preflight_bytes=bound)
                results.append(record)
                continue
            try:
                cold = client.generate(model, warmup_prompt, schema, settings)
                record["cold_start"] = _timing(cold)
            except OllamaError as exc:
                record.update(status="cold_start_failed", error=str(exc))
                results.append(record)
                continue
            for case in selected:
                prompt = build_prompt(catalog, case.email)
                fits, bound = preflight_prompt(prompt, settings.context_size, settings.output_tokens)
                for repeat in range(settings.repeats):
                    item: dict[str, Any] = {"case_id": case.id, "repeat": repeat + 1,
                        "expected": case.expected.model_dump(), "prompt_hash": sha256_text(prompt),
                        "preflight_bytes": bound, "preflight_fits": fits}
                    if not fits:
                        item.update(status="prompt_overflow", error="Conservative prompt bound exceeds context budget")
                    else:
                        try:
                            response = client.generate(model, prompt, schema, settings)
                            item["timing"] = _timing(response)
                            item["raw_response"] = response.get("response", "")
                            if not response.get("done", False) or response.get("done_reason") == "length":
                                item.update(status="truncated", error="Generation ended at token limit")
                            elif response.get("prompt_eval_count", 0) + settings.output_tokens > settings.context_size:
                                item.update(status="truncated", error="Actual prompt token count exceeded reserved context")
                            else:
                                try:
                                    decoded = json.loads(item["raw_response"])
                                except (ValueError, TypeError) as exc:
                                    item.update(status="invalid_json", error=str(exc))
                                else:
                                    try:
                                        prediction = schema_model.model_validate(decoded)
                                    except ValidationError as exc:
                                        item.update(status="schema_violation", error=str(exc))
                                    else:
                                        item["prediction"] = prediction.model_dump(mode="json")
                                        issues = validate_grounding(prediction, case.email)
                                        item["grounding_issues"] = issues
                                        item["status"] = "unsupported_reference" if any("reference" in x for x in issues) else ("unsupported_evidence" if issues else "valid")
                        except OllamaError as exc:
                            item.update(status="infrastructure_failure", error=str(exc))
                    record["predictions"].append(item)
            results.append(record)
        return {"mode": mode, "dataset_hash": dataset_hash, "prompt_template_hash": prompt_template_hash(catalog),
                "schema_hash": sha256_text(json.dumps(schema, sort_keys=True, ensure_ascii=False)),
                "settings": {"endpoint": settings.endpoint, "context_size": settings.context_size,
                             "output_tokens": settings.output_tokens, "temperature": settings.temperature,
                             "seed": settings.seed, "keep_alive": settings.keep_alive,
                             "timeout_seconds": settings.timeout_seconds, "retries": settings.retries,
                             "repeats": settings.repeats},
                "annotation_status": "synthetic_provisional", "gpu_telemetry": "unavailable",
                "models": results}
    finally:
        if own_client:
            client.http.close()


def _timing(response: dict) -> dict:
    return {"client_latency_seconds": response.get("client_latency_seconds"),
            "total_seconds": response.get("total_duration", 0) / 1e9,
            "load_seconds": response.get("load_duration", 0) / 1e9,
            "prompt_tokens": response.get("prompt_eval_count"),
            "generation_tokens": response.get("eval_count"),
            "generation_seconds": response.get("eval_duration", 0) / 1e9,
            "done_reason": response.get("done_reason")}
