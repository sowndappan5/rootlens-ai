from __future__ import annotations

import json
import random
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
    "unseen_failure",
)

CAUSES = {
    "database_pool_exhaustion": ("Database connection pool exhaustion", "database"),
    "payment_timeout": ("Payment service timeout", "payment"),
    "cache_failure": ("Cache failure", "cache"),
    "authentication_failure": ("Authentication service failure", "authentication"),
    "dependency_connectivity": ("Dependency connectivity failure", "api-gateway"),
    "configuration_failure": ("Application configuration failure", "payment"),
}

UNSEEN_MESSAGES = {
    "database_pool_exhaustion": "Lease wait queue climbed to saturation at storage tier",
    "payment_timeout": "Outbound settlement calls exceeded their deadline",
    "cache_failure": "Read requests to the memory tier stopped receiving replies",
    "authentication_failure": "Credential checks began returning blanket rejections",
    "dependency_connectivity": "The gateway could no longer reach one upstream endpoint",
    "configuration_failure": "The required currency option was absent during startup",
}


class SyntheticDatasetGenerator:
    """Create deterministic synthetic telemetry; labels are returned separately."""

    def __init__(self, seed: int = 2026) -> None:
        self.seed = seed

    def generate(self, scenario: str) -> tuple[list[dict], dict]:
        if scenario not in SCENARIOS:
            raise ValueError(f"Unknown scenario: {scenario}")
        rng = random.Random(f"{self.seed}:{scenario}")
        unseen_wording = self.seed % 2 == 1
        start = datetime(2026, 1, 1, tzinfo=UTC)
        records: list[dict] = []
        event_number = 0

        def add(seconds: int, service: str, severity: str, message: str, trace: str | None = None) -> None:
            nonlocal event_number
            event_number += 1
            timestamp = start + timedelta(seconds=seconds + rng.randint(-1, 1))
            records.append({
                "event_id": f"{scenario}-{self.seed}-{event_number:04d}",
                "timestamp": timestamp.isoformat().replace("+00:00", "Z"),
                "service_name": service,
                "severity": severity,
                "message": message,
                "trace_id": trace,
                "source": "synthetic",
            })

        for second in range(0, 120, 10):
            service = ["api-gateway", "order", "payment", "database"][second // 10 % 4]
            add(second, service, "INFO", "request completed normally")

        # Persistent background noise is present in incident and healthy cases.
        for second in range(0, 240, 30):
            add(second, "api-gateway", "WARNING", "legacy retry queue delayed one request")

        cause = CAUSES.get(scenario)
        if scenario == "healthy":
            for second in range(120, 240, 15):
                add(second, "api-gateway", "INFO", "health check passed")
        elif scenario in CAUSES:
            cause_name, service = cause
            messages = {
                "database_pool_exhaustion": "database connection pool exhausted; waiting for connection",
                "payment_timeout": "payment request timeout after 5000ms",
                "cache_failure": "cache connection refused; fallback cache unavailable",
                "authentication_failure": "authentication service rejected all tokens",
                "dependency_connectivity": "dependency connectivity failure connecting to order",
                "configuration_failure": "application configuration invalid: currency mode missing",
            }
            failure_message = UNSEEN_MESSAGES[scenario] if unseen_wording else messages[scenario]
            frequency = {
                "database_pool_exhaustion": 5,
                "payment_timeout": 6,
                "cache_failure": 5,
                "authentication_failure": 5,
                "dependency_connectivity": 4,
                "configuration_failure": 10,
            }[scenario]
            for second in range(125, 215, frequency):
                add(second, service, "ERROR", failure_message)

            if scenario == "database_pool_exhaustion":
                add(216, "order", "WARNING", "database request retry delayed")
            elif scenario == "payment_timeout":
                add(218, "order", "WARNING", "payment dependency returned timeout")
            elif scenario == "cache_failure":
                add(220, "order", "ERROR", "cache read failure")
            elif scenario == "authentication_failure":
                add(220, "api-gateway", "ERROR", "authentication dependency failure")
            elif scenario == "configuration_failure":
                add(220, "order", "ERROR", "payment processing unavailable")
        elif scenario == "multiple_failures":
            for second in range(125, 215, 8):
                add(second, "cache", "ERROR", "cache connection refused")
                add(second + 1, "payment", "ERROR", "payment request timeout")
            for second in range(130, 215, 15):
                add(second, "order", "ERROR", "upstream operation failed")
        elif scenario == "ambiguous":
            add(125, "order", "WARNING", "intermittent operation warning")
            add(126, "payment", "WARNING", "intermittent operation warning")
        elif scenario == "duplicate_logs":
            for duplicate in range(80):
                add(120 + duplicate % 20, "database", "ERROR", "database connection pool exhausted")
        elif scenario == "malformed":
            add(125, "database", "ERROR", "database connection pool exhausted")
            records.append({
                "event_id": f"{scenario}-{self.seed}-invalid",
                "timestamp": "not-a-time",
                "service_name": "database",
                "message": "malformed synthetic record",
            })
        elif scenario == "distractor_errors":
            # Persistent/low-volume unrelated error plus a distinct, sustained payment incident.
            for second in range(10, 120, 30):
                add(second, "order", "ERROR", "deprecated route returned an error")
            for second in range(125, 215, 6):
                add(second, "payment", "ERROR", "payment request timeout after 5000ms")
        elif scenario == "unseen_failure":
            for second in range(125, 215, 6):
                add(second, "queue", "ERROR", "consumer lag grew while messages remained unacknowledged")

        expected = []
        if scenario in CAUSES:
            cause_name, root_service = cause
            expected = [{"cause": cause_name, "service": root_service}]
        elif scenario == "multiple_failures":
            expected = [
                {"cause": "Cache failure", "service": "cache"},
                {"cause": "Payment service timeout", "service": "payment"},
            ]
        elif scenario == "distractor_errors":
            expected = [{"cause": "Payment service timeout", "service": "payment"}]

        ground_truth = {
            "scenario_id": scenario,
            "expected_root_causes": expected,
            "expected_root_cause_services": [item["service"] for item in expected],
            "incident_start": "2026-01-01T00:02:00Z",
            "synthetic": True,
            "wording_split": "unseen" if unseen_wording and scenario in CAUSES else "development",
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
