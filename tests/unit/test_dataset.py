from rootlens.dataset.generator import SyntheticDatasetGenerator


def test_synthetic_generation_is_seeded_and_keeps_labels_separate():
    first_records, first_labels = SyntheticDatasetGenerator(seed=2026).generate(
        "database_pool_exhaustion"
    )
    repeat_records, repeat_labels = SyntheticDatasetGenerator(seed=2026).generate(
        "database_pool_exhaustion"
    )
    alternate_records, alternate_labels = SyntheticDatasetGenerator(seed=101).generate(
        "database_pool_exhaustion"
    )

    assert first_records == repeat_records
    assert first_labels == repeat_labels
    assert first_records != alternate_records
    assert "expected_root_causes" not in first_records[0]
    assert first_labels["expected_root_cause_services"] == ["database"]
    assert first_labels["wording_split"] == "development"
    assert alternate_labels["wording_split"] == "unseen"


def test_simultaneous_scenario_has_separate_multi_cause_ground_truth():
    records, labels = SyntheticDatasetGenerator().generate("multiple_failures")
    assert labels["expected_root_cause_services"] == ["cache", "payment"]
    assert all("expected_root_causes" not in record for record in records)
