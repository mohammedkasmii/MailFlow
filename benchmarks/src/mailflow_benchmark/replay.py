"""Derive hybrid outputs from saved simplified predictions without inference."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from .catalog import Catalog
from .config import Settings
from .dataset import load_dataset
from .extraction import ReferenceExtractor
from .guardrails import evaluate_priority
from .prompt import sha256_text
from .runner_v2 import _challenge
from .variants import inference_model, prompt_for, prompt_hash, rules_hash


def replay_hybrid(source: dict, dataset_path: Path) -> dict:
    if source.get("variant") != "simplified_schema" or source.get("transport") != "generate" or source.get("mode") != "development":
        raise ValueError("Hybrid replay requires a development simplified-schema generate run")
    catalog = Catalog()
    if source["dataset_kind"] == "challenge":
        cases, dataset_hash = _challenge(dataset_path, catalog)
    else:
        cases, dataset_hash = load_dataset(dataset_path, catalog)
        cases = [x for x in cases if x.split == "development"]
    if source["dataset_hash"] != dataset_hash or source["rule_config_hash"] != rules_hash():
        raise ValueError("Dataset or rule configuration changed since inference")
    schema = inference_model(catalog, "hybrid").model_json_schema()
    schema_hash = sha256_text(json.dumps(schema, sort_keys=True, ensure_ascii=False))
    if source["schema_hash"] != schema_hash or source["prompt_template_hash"] != prompt_hash(catalog, "hybrid", "generate"):
        raise ValueError("B and C inference inputs differ; do not replay")
    emails = {x.id: x.email for x in cases}
    replayed = copy.deepcopy(source)
    replayed.update(variant="hybrid", rule_config_enabled=True, inference_reused=True,
                    replay_source_sha256=sha256_text(json.dumps(source, ensure_ascii=False, sort_keys=True)))
    extractor = ReferenceExtractor()
    for model in replayed["models"]:
        for position, item in enumerate(model["predictions"]):
            if item.get("case_id") not in emails:  # Phase 4.2.2: fail by position, not identifier
                raise ValueError(f"Replay record {position} refers to a case absent from the dataset")
            email = emails[item["case_id"]]
            if item["status"] == "security_bypass":
                item["priority_decision"] = {"original_priority": None, "final_priority": "P4",
                    "matched_rule_ids": [], "evidence": [], "route": "automatic_security"}
                continue
            system, user = prompt_for(catalog, email, "hybrid", "generate")
            if item.get("prompt_hash") and item["prompt_hash"] != sha256_text((system or "") + user):
                raise ValueError(f"Prompt changed at replay record {position}")
            if item["status"] == "valid":
                raw = item["prediction"]["priority"]
                decision = evaluate_priority(email, raw)
                item["priority_decision"] = decision
                item["raw_priority"] = raw
                item["final_priority"] = decision["final_priority"]
                item["prediction"]["priority"] = decision["final_priority"]
                references = extractor.extract(email)
                item["prediction"]["extracted_references"] = references
                item["prediction"]["field_availability"]["extracted_references"] = "candidate_unverified"
            else:
                item["priority_decision"] = evaluate_priority(email, None)
                item["final_priority"] = None
                item["review_route"] = item["priority_decision"]["route"]
    return replayed
