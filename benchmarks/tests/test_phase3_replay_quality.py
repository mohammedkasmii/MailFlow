import json
from dataclasses import replace
from pathlib import Path
from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.config import Settings
from mailflow_benchmark.dataset_quality import audit_development
from mailflow_benchmark.payload_export import export_payloads
from mailflow_benchmark.replay import replay_hybrid
from mailflow_benchmark.runner_v2 import run_variant
from mailflow_benchmark.variants import inference_model, prompt_for


class Client:
    def models(self):
        return {"qwen2.5:7b": "fake-digest"}

    def resident_models(self):
        return set()

    def generate(self, model, prompt, schema, settings):
        return {"response": json.dumps({"category_ids": ["CAT_DEVIS"], "priority": "P2",
            "business_action_required": True, "requires_review": False, "reason_fr": "Devis demandé."}),
            "done": True, "done_reason": "stop", "client_latency_seconds": .1,
            "prompt_eval_count": 700, "eval_count": 40, "eval_duration": 50000000,
            "load_duration": 1000, "total_duration": 100000000}


def test_b_c_inputs_identical_and_replay_does_not_infer(tmp_path: Path):
    settings = replace(Settings(), models=("qwen2.5:7b",))
    original = run_variant("smoke", settings, "simplified_schema", client=Client())
    catalog = Catalog()
    assert inference_model(catalog, "simplified_schema").model_json_schema() == inference_model(catalog, "hybrid").model_json_schema()
    email = {"sender": "x@exemple.invalid", "subject": "Devis", "body": "Véhicule bloqué; réponse aujourd'hui.",
             "quoted_history": "", "attachment_name": ""}
    assert prompt_for(catalog, email, "simplified_schema", "generate") == prompt_for(catalog, email, "hybrid", "generate")
    original["mode"] = "development"  # mock run with smoke-selected development records
    replayed = replay_hybrid(original, settings.dataset)
    assert replayed["inference_reused"] is True
    assert replayed["models"][0]["predictions"][1]["priority_decision"]["final_priority"] == "P1"
    assert original["models"][0]["predictions"][1]["prediction"]["priority"] == "P2"


def test_payload_export_and_quality_are_read_only(tmp_path: Path):
    settings = replace(Settings(), models=("qwen2.5:7b",))
    result = run_variant("smoke", settings, "simplified_schema", client=Client())
    export_payloads(result, settings.dataset, tmp_path)
    records = [json.loads(line) for line in (tmp_path / "prompts.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(records) == 4
    assert all("expected" not in json.dumps(x["request_payload"]) for x in records)
    quality = audit_development()
    assert quality["splits"]["combined"]["total"] == 70
    assert quality["contrast_pair_count"] == 12
    assert not quality["exact_duplicate_groups"]
