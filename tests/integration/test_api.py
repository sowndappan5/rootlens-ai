import json

from fastapi.testclient import TestClient

from rootlens.api.app import app
from rootlens.dataset.generator import SyntheticDatasetGenerator

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_scenario_and_investigation():
    scenarios = client.get("/api/v1/scenarios").json()["scenarios"]
    assert "database_pool_exhaustion" in scenarios
    sample = client.get("/api/v1/scenarios/database_pool_exhaustion").json()
    assert sample["synthetic"] is True
    assert "ground_truth" not in sample
    records, _ = SyntheticDatasetGenerator().generate("database_pool_exhaustion")
    response = client.post("/api/v1/investigate", json={
        "telemetry": json.dumps(records),
        "window_seconds": 300,
    })
    assert response.status_code == 200
    report = response.json()
    assert report["status"] == "localized"
    assert report["ranked_candidates"]
    assert report["evidence_timeline"]


def test_healthy_investigation_is_not_localized():
    records, _ = SyntheticDatasetGenerator().generate("healthy")
    response = client.post("/api/v1/investigate", json={"telemetry": json.dumps(records)})
    assert response.status_code == 200
    assert response.json()["status"] == "inconclusive"


def test_persistent_background_noise_does_not_hide_incident():
    records, truth = SyntheticDatasetGenerator().generate("distractor_errors")
    response = client.post("/api/v1/investigate", json={"telemetry": json.dumps(records)})
    report = response.json()
    assert response.status_code == 200
    assert truth["expected_root_cause_services"] == ["payment"]
    assert report["ranked_candidates"][0]["service_name"] == "payment"


def test_unseen_failure_is_reported_as_inconclusive_with_traceable_candidate():
    records, _ = SyntheticDatasetGenerator(seed=101).generate("database_pool_exhaustion")
    response = client.post("/api/v1/investigate", json={"telemetry": json.dumps(records)})
    report = response.json()
    assert response.status_code == 200
    assert report["status"] == "inconclusive"
    assert report["ranked_candidates"][0]["service_name"] == "database"
    assert report["ranked_candidates"][0]["root_cause"].startswith("Unclassified abnormal pattern")


def test_simultaneous_incidents_return_both_supported_service_candidates():
    records, truth = SyntheticDatasetGenerator().generate("multiple_failures")
    response = client.post("/api/v1/investigate", json={"telemetry": json.dumps(records)})
    report = response.json()
    ranked = {candidate["service_name"] for candidate in report["ranked_candidates"][:3]}
    assert response.status_code == 200
    assert set(truth["expected_root_cause_services"]).issubset(ranked)


def test_malformed_record_is_reported_without_discarding_valid_events():
    records, _ = SyntheticDatasetGenerator().generate("malformed")
    response = client.post("/api/v1/investigate", json={"telemetry": json.dumps(records)})
    report = response.json()
    assert response.status_code == 200
    assert report["processed_event_count"] == len(records) - 1
    assert any(issue["code"] == "invalid_record" for issue in report["validation_issues"])


def test_upload_limit_and_type():
    response = client.post(
        "/api/v1/investigate/upload",
        files={"file": ("events.bin", b"x", "application/octet-stream")},
    )
    assert response.status_code == 415
