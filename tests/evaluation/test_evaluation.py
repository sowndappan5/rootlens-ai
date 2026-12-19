from rootlens.evaluation import run_evaluation


def test_synthetic_evaluation_smoke():
    results = run_evaluation()
    dev = results["development"]
    held_out = results["held_out_synthetic"]
    assert dev["instance_count"] == 13
    assert held_out["instance_count"] == 26
    assert dev["root_cause_service_top1"]["denominator"] == 8
    assert held_out["root_cause_service_top3"]["denominator"] == 16
    assert dev["failure_mechanism_top1"]["rate"] == 1.0
    assert held_out["failure_mechanism_top1"] == {
        "numerator": 4,
        "denominator": 16,
        "rate": 0.25,
    }
    assert held_out["incident_abstention_rate"]["rate"] == 0.75
    assert dev["ambiguous_abstention_rate"] == {"numerator": 1, "denominator": 1, "rate": 1.0}
    assert held_out["unseen_failure_abstention_rate"]["rate"] == 1.0
    assert held_out["malformed_record_detection_rate"]["rate"] == 1.0
    assert held_out["evidence_id_traceability"]["rate"] == 1.0
    assert held_out["baseline_top1_hits"]["most_frequent_error"]["denominator"] == 16
    assert held_out["baseline_top1_hits"]["dependency_only"]["denominator"] == 16
    assert held_out["baseline_top1_hits"]["most_frequent_error"]["rate"] == 1.0
