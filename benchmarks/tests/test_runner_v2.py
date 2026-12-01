import json
from dataclasses import replace
from pathlib import Path
from mailflow_benchmark.config import Settings
from mailflow_benchmark.ollama import OllamaError
from mailflow_benchmark.runner_v2 import run_variant
from mailflow_benchmark.runner_v2 import _classify
from mailflow_benchmark.variants import inference_model
from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.extraction import ReferenceExtractor
from mailflow_benchmark.synthetic_boundary import SyntheticRegistry


class FakeClient:
    def __init__(self, available=True, fail_warmup=False):
        self.available = available
        self.fail_warmup = fail_warmup
        self.calls = 0

    def models(self):
        return {"qwen2.5:7b": "fake-digest"} if self.available else {}

    def resident_models(self):
        return set()

    def generate(self, model, prompt, schema, settings):
        self.calls += 1
        if self.fail_warmup:
            raise OllamaError("synthetic timeout", 1)
        return {"response": json.dumps({"category_ids": ["CAT_DEVIS"], "priority": "P2",
            "business_action_required": True, "requires_review": False, "reason_fr": "Devis en cours."}),
            "done": True, "done_reason": "stop", "client_latency_seconds": .1,
            "prompt_eval_count": 700, "eval_count": 40, "eval_duration": 50000000,
            "load_duration": 2000000000 if self.calls == 1 else 5000000,
            "total_duration": 100000000, "_retry_count": 0}

    def chat(self, model, system, user, schema, settings):
        return self.generate(model, system + user, schema, settings)


def test_missing_model_and_warmup_failure_populate_cases(tmp_path):
    settings = replace(Settings(), models=("qwen2.5:7b",))
    missing = run_variant("smoke", settings, "simplified_schema", client=FakeClient(available=False))
    assert len(missing["models"][0]["predictions"]) == 3
    assert all(x["status"] == "model_unavailable" for x in missing["models"][0]["predictions"])
    failed = run_variant("smoke", settings, "simplified_schema", client=FakeClient(fail_warmup=True))
    assert len(failed["models"][0]["predictions"]) == 3
    assert failed["models"][0]["warmup_retry_count"] == 1


def test_checkpoint_resume_and_chat_record(tmp_path: Path):
    settings = replace(Settings(), models=("qwen2.5:7b",))
    checkpoint = tmp_path / "progress.json"
    fake = FakeClient()
    result = run_variant("smoke", settings, "simplified_schema", transport="chat", client=fake, checkpoint=checkpoint)
    assert len(result["models"][0]["predictions"]) == 3
    assert result["models"][0]["warmups"][0]["load_confirmed_cold"] is True
    assert checkpoint.exists()
    calls = fake.calls
    again = run_variant("smoke", settings, "simplified_schema", transport="chat", client=fake, checkpoint=checkpoint, resume=True)
    assert fake.calls == calls
    assert again["transport"] == "chat"


def test_hybrid_invalid_p1_routes_urgent_review():
    class Invalid(FakeClient):
        def generate(self, model, prompt, schema, settings):
            response = super().generate(model, prompt, schema, settings)
            response["response"] = '{"category_ids":["CAT_FAKE"],"priority":"P1","business_action_required":true,"requires_review":false,"reason_fr":"Texte invalide."}'
            return response

    result = run_variant("smoke", replace(Settings(), models=("qwen2.5:7b",)), "hybrid", client=Invalid())
    p1 = next(x for x in result["models"][0]["predictions"] if x["case_id"] == "DEV-009")
    assert p1["status"] == "schema_violation"
    assert p1["raw_priority"] == "P1"
    assert p1["final_priority"] is None
    assert p1["review_route"] == "urgent_review"


def test_resume_retries_failed_work_without_losing_attempts(tmp_path: Path):
    settings = replace(Settings(), models=("qwen2.5:7b",))
    checkpoint = tmp_path / "progress.json"
    run_variant("smoke", settings, "simplified_schema", client=FakeClient(fail_warmup=True), checkpoint=checkpoint)
    recovered = run_variant("smoke", settings, "simplified_schema", client=FakeClient(), checkpoint=checkpoint, resume=True)
    record = recovered["models"][0]
    assert len(record["predictions"]) == 3
    assert len(record["prior_attempts"]) == 3
    assert all(x["status"] == "valid" for x in record["predictions"])


def test_otp_bypasses_scored_inference(tmp_path: Path):
    fixture = {"provenance": "Original synthetic development challenge; provisional", "cases": [
        {"id": "CHAL-OTP", "scenario_id": "CHAL-OTP", "split": "development",
         "annotation_status": "synthetic_provisional",
         "email": {"sender": "security@exemple.invalid", "subject": "Code de connexion",
                   "body": "Code de connexion [CODE_FICTIF].", "quoted_history": "", "attachment_name": ""},
         "expected": {"primary_category_id": "CAT_AUTO_SYSTEME", "category_ids": ["CAT_AUTO_SYSTEME"],
                      "priority": "P4", "business_action_required": False, "requires_review": False}}]}
    path = tmp_path / "challenge.json"
    path.write_text(json.dumps(fixture), encoding="utf-8")
    fake = FakeClient()
    result = run_variant("development", replace(Settings(), models=("qwen2.5:7b",), dataset=path),
                         "hybrid", dataset_kind="challenge", client=fake,
                         registry=SyntheticRegistry.for_test_fixture(path, "challenge"))
    assert fake.calls == 1  # warm-up only
    item = result["models"][0]["predictions"][0]
    assert item["status"] == "security_bypass" and item["final_priority"] == "P4"


def test_mistyped_reference_is_rejected_without_discarding_classification():
    email = {"sender": "x@exemple.invalid", "subject": "Devis D700001", "body": "Merci de valider le devis.",
             "quoted_history": "", "attachment_name": ""}
    raw = {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS"], "intent_ids": [],
           "priority": "P3", "business_action_required": True, "requires_review": False,
           "flags": [], "reason_fr": "Accord sur devis demandé.",
           "evidence": [{"source": "body", "text": "Merci de valider le devis."}],
           "extracted_references": [{"kind": "registration", "value": "D700001", "source": "subject"}]}
    item = {"raw_response": json.dumps(raw), "context_postflight": "fits_observed"}
    _classify(item, {"done": True, "done_reason": "stop"}, inference_model(Catalog(), "enhanced_prompt"),
              email, "enhanced_prompt", ReferenceExtractor())
    assert item["status"] == "valid"
    assert item["prediction"]["extracted_references"] == []
    assert len(item["rejected_references"]) == 1
