from pathlib import Path
from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.metrics import summarize
from mailflow_benchmark.report import write_reports


def test_metrics_and_report(tmp_path: Path):
    expected = {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS"], "priority": "P1",
                "business_action_required": True, "requires_review": False}
    prediction = {**expected}
    run = {"mode": "smoke", "dataset_hash": "x", "prompt_template_hash": "y", "settings": {},
           "annotation_status": "synthetic_provisional", "gpu_telemetry": "unavailable",
           "models": [{"model": "fake", "model_digest": "digest", "status": "completed", "cold_start": {"client_latency_seconds": 1},
                       "predictions": [{"case_id": "DEV-001", "repeat": 1, "status": "valid", "expected": expected,
                                        "prediction": prediction, "timing": {"client_latency_seconds": .2, "prompt_tokens": 100,
                                        "generation_tokens": 20, "generation_seconds": .1}}]}]}
    summary = write_reports(run, tmp_path)
    model = summary["models"][0]
    assert model["micro"]["f1"] == 1
    assert model["p1"]["recall"] == 1
    assert model["generation_tokens_per_second"] == 200
    assert (tmp_path / "report.md").exists()
    assert (tmp_path / "predictions.csv").exists()


def test_no_valid_predictions_have_no_semantic_score():
    run = {"mode": "smoke", "dataset_hash": "x", "prompt_template_hash": "y", "settings": {},
           "annotation_status": "synthetic_provisional", "gpu_telemetry": "unavailable",
           "models": [{"model": "fake", "model_digest": "digest", "status": "completed",
                       "predictions": [{"case_id": "DEV-009", "repeat": 1, "status": "schema_violation",
                                        "expected": {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS"],
                                                     "priority": "P1", "business_action_required": True,
                                                     "requires_review": False}}]}]}
    model = summarize(run, Catalog())["models"][0]
    assert model["micro"]["f1"] is None
    assert model["p1"]["recall"] is None
    assert model["p1_unscored_cases"] == 1
