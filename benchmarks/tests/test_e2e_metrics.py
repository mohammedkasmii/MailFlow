from mailflow_benchmark.metrics_v2 import summarize_e2e


def expected(category="CAT_DEVIS", priority="P1", action=True):
    return {"primary_category_id": category, "category_ids": [category], "priority": priority,
            "business_action_required": action, "requires_review": False}


def test_rejections_are_false_negatives_and_p1_misses():
    run = {"mode": "smoke", "dataset_hash": "x", "prompt_template_hash": "y", "schema_hash": "z",
           "settings": {}, "annotation_status": "synthetic_provisional", "gpu_telemetry": "unavailable",
           "models": [{"model": "a", "model_digest": "a", "status": "completed",
                       "predictions": [{"case_id": "DEV-009", "repeat": 1, "expected": expected(),
                                        "status": "schema_violation", "raw_response": '{"priority":"P1"}',
                                        "review_route": "urgent_review"}]},
                      {"model": "b", "model_digest": "b", "status": "completed",
                       "predictions": [{"case_id": "DEV-009", "repeat": 1, "expected": expected(),
                                        "status": "valid", "raw_priority": "P2", "final_priority": "P2",
                                        "prediction": expected() | {"priority": "P2"}}]}]}
    a, b = summarize_e2e(run)["models"]
    ea, eb = a["end_to_end"], b["end_to_end"]
    assert ea["category_micro"]["fn"] == 1 and ea["category_micro"]["f1"] == 0
    assert ea["p1_recall"] == 0 and ea["invalid_or_missing_p1_count"] == 1
    assert ea["correctly_routed_fallback_p1_count"] == 1
    assert eb["critical_under_prioritization_count"] == 1 and eb["p1_raw_misses"] == 1
    assert len(ea["fixed_support_categories"]) == len(eb["fixed_support_categories"]) == 1
    assert ea["priority_confusion"]["P1"]["INVALID_OR_NO_PREDICTION"] == 1


def test_three_state_action_and_false_urgent():
    run = {"mode": "smoke", "dataset_hash": "x", "prompt_template_hash": "y", "schema_hash": "z",
           "settings": {}, "annotation_status": "synthetic_provisional", "gpu_telemetry": "unavailable",
           "models": [{"model": "a", "model_digest": "a", "status": "completed", "predictions": [
               {"case_id": "x", "repeat": 1, "expected": expected("CAT_A_QUALIFIER", "P3", None),
                "status": "valid", "prediction": expected("CAT_A_QUALIFIER", "P1", None) | {"requires_review": True}},
               {"case_id": "y", "repeat": 1, "expected": expected("CAT_INFO_SUIVI", "P4", False),
                "status": "model_unavailable"}]}]}
    e = summarize_e2e(run)["models"][0]["end_to_end"]
    assert e["business_action_confusion"]["unknown"]["unknown"] == 1
    assert e["business_action_confusion"]["false"]["NO_PREDICTION"] == 1
    assert e["business_action_three_state_accuracy"] == .5
    assert e["false_urgent_alert_rate"] == .5
    assert e["review_queue_rate"] == 1
