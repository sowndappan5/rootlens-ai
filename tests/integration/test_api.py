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


def test_upload_limit_and_type():
    response = client.post(
        "/api/v1/investigate/upload",
        files={"file": ("events.bin", b"x", "application/octet-stream")},
    )
    assert response.status_code == 415
