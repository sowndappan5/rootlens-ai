from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

SCENARIOS = (
    "database_pool_exhaustion",
    "payment_timeout",
    "cache_failure",
    "authentication_failure",
    "dependency_connectivity",
    "configuration_failure",
    "healthy",
    "multiple_failures",
    "ambiguous",
    "duplicate_logs",
    "malformed",
    "distractor_errors",
)

CAUSES = {
    "database_pool_exhaustion": "Database connection pool exhaustion",
    "payment_timeout": "Payment service timeout",
    "cache_failure": "Cache failure",
    "authentication_failure": "Authentication service failure",
    "dependency_connectivity": "Dependency connectivity failure",
    "configuration_failure": "Application configuration failure",
}


class SyntheticDatasetGenerator:
    def __init__(self, seed: int = 2027) -> None:
        self.seed = seed

    def generate(self, scenario: str) -> tuple[list[dict], dict]:
        if scenario not in SCENARIOS:
            raise ValueError(f"Unknown scenario: {scenario}")
        start = datetime(2026, 1, 1, tzinfo=UTC)
        records: list[dict] = []
        event_number = 0

        def add(seconds: int, service: str, severity: str, message: str, trace: str | None = None) -> None:
            nonlocal event_number
            event_number += 1
            records.append({
                "event_id": f"{scenario}-{event_number:04d}",
                "timestamp": (start + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z"),
                "service_name": service,
                "severity": severity,
                "message": message,
                "trace_id": trace,
                "source": "synthetic",
            })

        for second in range(0, 120, 10):
            service = ["api-gateway", "order", "payment", "database"][second // 10 % 4]
            add(second, service, "INFO", "request completed normally")

        if scenario == "healthy":
            for second in range(120, 240, 15):
                add(second, "api-gateway", "INFO", "health check passed")
        elif scenario == "database_pool_exhaustion":
            for second in range(120, 210, 5):
                add(second, "database", "ERROR", "database connection pool exhausted; waiting for connection")
            add(215, "order", "WARNING", "database request retry delayed")
        elif scenario == "payment_timeout":
            for second in range(125, 225, 6):
                add(second, "payment", "ERROR", "payment request timeout after 5000ms")
            add(230, "order", "WARNING", "payment dependency returned timeout")
        elif scenario == "cache_failure":
            for second in range(130, 220, 5):
                add(second, "cache", "CRITICAL", "cache connection refused; fallback cache unavailable")
            add(225, "order", "ERROR", "cache read failure")
        elif scenario == "authentication_failure":
            for second in range(125, 215, 5):
                add(second, "authentication", "CRITICAL", "authentication service rejected all tokens")
            add(220, "api-gateway", "ERROR", "authentication dependency failure")
        elif scenario == "dependency_connectivity":
            for second in range(125, 205, 4):
                add(second, "api-gateway", "ERROR", "dependency connectivity failure connecting to order")
        elif scenario == "configuration_failure":
            for second in range(125, 215, 10):
                add(second, "payment", "CRITICAL", "application configuration invalid: currency mode missing")
        elif scenario == "multiple_failures":
            for second in range(125, 205, 8):
                add(second, "cache", "ERROR", "cache connection refused")
                add(second + 1, "payment", "ERROR", "payment request timeout")
        elif scenario == "ambiguous":
            add(125, "order", "WARNING", "intermittent request warning")
            add(126, "payment", "WARNING", "intermittent request warning")
        elif scenario == "duplicate_logs":
            for duplicate in range(80):
                add(120 + (duplicate % 20), "database", "ERROR", "database connection pool exhausted")
        elif scenario == "malformed":
            add(125, "database", "ERROR", "database connection pool exhausted")
            records.append({"timestamp": "not-a-time", "service_name": "database", "message": "bad"})
        elif scenario == "distractor_errors":
            add(125, "order", "ERROR", "deprecated API warning in old route")
            add(130, "payment", "ERROR", "payment request timeout")
            add(240, "api-gateway", "INFO", "traffic recovered")

        ground_truth = {
            "scenario_id": scenario,
            "known_injected_failure": CAUSES.get(scenario),
            "affected_service": None,
            "incident_start": "2026-01-01T00:02:00Z",
            "expected_propagation_path": [],
            "synthetic": True,
        }
        return records, ground_truth

    def write_dataset(self, directory: str | Path) -> None:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        for scenario in SCENARIOS:
            records, ground_truth = self.generate(scenario)
            (directory / f"{scenario}.json").write_text(
                json.dumps({"scenario_id": scenario, "synthetic": True, "records": records}, indent=2),
                encoding="utf-8",
            )
            (directory / f"{scenario}.ground_truth.json").write_text(
                json.dumps(ground_truth, indent=2),
                encoding="utf-8",
            )
