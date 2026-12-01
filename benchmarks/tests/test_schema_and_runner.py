import json
from dataclasses import replace
import pytest
from pydantic import ValidationError
from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.config import Settings
from mailflow_benchmark.runner import run
from mailflow_benchmark.schemas import make_classification_model, validate_grounding


def prediction():
    return {"primary_category_id": "CAT_MISSION_EXPERTISE", "category_ids": ["CAT_MISSION_EXPERTISE"],
        "intent_ids": ["REQUEST_EXPERTISE"], "priority": "P3", "business_action_required": True,
        "requires_review": False, "flags": [], "reason_fr": "Demande d'expertise explicite.",
        "evidence": [{"source": "body", "text": "Merci d'expertiser"}],
        "extracted_references": [{"kind": "claim_reference", "value": "D800001", "source": "body"}]}


def test_closed_schema_and_grounding():
    schema = make_classification_model(Catalog())
    email = {"body": "Merci d'expertiser le véhicule. Sinistre D800001."}
    assert validate_grounding(schema.model_validate(prediction()), email) == []
    bad = prediction() | {"category_ids": ["CAT_FAKE"]}
    with pytest.raises(ValidationError):
        schema.model_validate(bad)
    bad = prediction() | {"priority": "P0"}
    with pytest.raises(ValidationError):
        schema.model_validate(bad)
    bad = prediction()
    bad["extracted_references"] = [{"kind": "claim_reference", "value": "D999999", "source": "body"}]
    assert "unsupported reference" in validate_grounding(schema.model_validate(bad), email)[0]


class FakeClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def models(self):
        return {"qwen2.5:7b": "sha256:fake"}

    def generate(self, model, prompt, schema, settings):
        self.calls.append((model, prompt, schema, settings))
        return {"response": self.response, "done": True, "done_reason": "stop", "client_latency_seconds": .01,
                "prompt_eval_count": 100, "eval_count": 30, "total_duration": 10000000,
                "load_duration": 1000000, "eval_duration": 5000000}


def test_mocked_smoke_sequential_and_invalid_visible():
    fake = FakeClient("not json")
    result = run("smoke", replace(Settings(), models=("qwen2.5:7b",)), fake)
    assert len(fake.calls) == 4  # cold load + three warm requests
    assert len(result["models"][0]["predictions"]) == 3
    assert all(x["status"] == "invalid_json" for x in result["models"][0]["predictions"])
    assert result["models"][0]["cold_start"]["load_seconds"] == .001


def test_mocked_unavailable_model():
    result = run("smoke", replace(Settings(), models=("missing:1",)), FakeClient("{}"))
    assert result["models"][0]["status"] == "model_unavailable"
