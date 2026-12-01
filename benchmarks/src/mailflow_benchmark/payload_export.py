"""Reconstruct exact Ollama request values from saved run and immutable inputs."""
from __future__ import annotations

import json
from pathlib import Path
from .catalog import Catalog
from .dataset import load_dataset
from .prompt import sha256_text
from .runner_v2 import WARMUP_EMAIL, _challenge
from .request_gate import gate_request
from .variants import inference_model


def export_payloads(run: dict, dataset_path: Path, destination: Path) -> None:
    catalog = Catalog()
    if run["dataset_kind"] in ("challenge", "synthetic"):
        cases, digest = _challenge(dataset_path, catalog)
    else:
        cases, digest = load_dataset(dataset_path, catalog)
    if digest != run["dataset_hash"]:
        raise ValueError("Dataset changed since run")
    email_by_id = {x.id: x.email for x in cases}
    schema = inference_model(catalog, run["variant"]).model_json_schema()
    if sha256_text(json.dumps(schema, sort_keys=True, ensure_ascii=False)) != run["schema_hash"]:
        raise ValueError("Schema changed since run")
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    settings = run["settings"]
    records = []
    for model in run["models"]:
        # Phase 4.2.2: a run record naming an unknown case fails by position, not by identifier.
        for position, x in enumerate(model["predictions"]):
            if x.get("case_id") not in email_by_id:
                raise ValueError(f"Run record {position} refers to a case absent from the dataset")
        for phase, case_id, email, item in [
            *[("warmup", None, WARMUP_EMAIL, None) for _ in model.get("warmups", [])],
            *[("scored", x["case_id"], email_by_id[x["case_id"]], x) for x in model["predictions"]]]:
            if item and item["status"] in ("security_bypass", "security_review", "input_validation_hold"):
                records.append({"model": model["model"], "case_id": case_id,
                                "phase": phase, "inference_bypassed": True, "reason": item["status"]})
                continue
            if item and item["status"] in ("model_unavailable", "warmup_failed", "no_prediction_infrastructure_stop"):
                records.append({"model": model["model"], "case_id": case_id,
                                "phase": phase, "inference_bypassed": True, "reason": item["status"]})
                continue
            # Phase 4.2.1: the export passes through the same gate as the runner. Candidate runs
            # rebuild the request from the gated text; legacy runs sent the raw email, so their
            # record is written only if the gate would have sent it unchanged. Otherwise the
            # record is withheld with content-free diagnostics.
            gated = gate_request(catalog, email, run["variant"], run["transport"])
            unchanged = gated.allowed and gated.screen.route == "pass" and gated.screen.email == email
            if not gated.allowed or not (run.get("candidate_phase31") or unchanged):
                records.append({"model": model["model"], "case_id": case_id, "phase": phase,
                                "inference_bypassed": True, "reason": "withheld_by_security_gate",
                                "gate_route": gated.screen.route,
                                "gate_rules": list(gated.screen.matched_rules),
                                "gate_diagnostics": list(gated.screen.diagnostics)})
                continue
            system, user = gated.system, gated.user
            if item and item.get("prompt_hash") and sha256_text((system or "") + user) != item["prompt_hash"]:
                raise ValueError(f"Prompt mismatch at export record {len(records)}")
            options = {"temperature": settings["temperature"], "num_ctx": settings["context_size"],
                       "num_predict": settings["output_tokens"], "seed": settings["seed"]}
            if run["transport"] == "chat":
                path = "/api/chat"
                payload = {"model": model["model"], "messages": [{"role": "system", "content": system},
                    {"role": "user", "content": user}], "format": schema, "stream": False,
                    "keep_alive": settings["keep_alive"], "options": options}
            else:
                path = "/api/generate"
                payload = {"model": model["model"], "prompt": user, "format": schema,
                           "stream": False, "keep_alive": settings["keep_alive"], "options": options}
            records.append({"model": model["model"], "model_digest": model["model_digest"],
                            "phase": phase, "case_id": case_id, "inference_bypassed": False,
                            "system_prompt": system, "user_prompt": user,
                            "prompt_sha256": sha256_text((system or "") + user),
                            "http_path": path, "request_payload": payload})
    with (destination / "prompts.jsonl").open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
