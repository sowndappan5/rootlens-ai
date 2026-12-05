from rootlens.evaluation import run_evaluation


def test_synthetic_evaluation_smoke():
    results = run_evaluation()
    assert results["top1_accuracy"] >= 0.8
    assert results["top3_accuracy"] >= 0.8
    assert results["ambiguous_abstention_rate"] == 1.0
