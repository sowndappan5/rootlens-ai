from __future__ import annotations

import re

from rootlens.anomaly_detection.detector import Anomaly
from rootlens.schemas.results import Candidate, Evidence, FactorScores

CAUSE_RULES = (
    (
        "Database connection pool exhaustion",
        re.compile(r"\b(?:connection|db)\s+pool\s+(?:is\s+)?(?:exhausted|saturated|full)\b", re.IGNORECASE),
    ),
    (
        "Payment service timeout",
        re.compile(r"\bpayment\s+(?:(?:service|request)\s+)?timeout\b", re.IGNORECASE),
    ),
    (
        "Cache failure",
        re.compile(r"\bcache\b.*\b(?:connection refused|unavailable|read failure)\b", re.IGNORECASE),
    ),
    (
        "Authentication service failure",
        re.compile(r"\bauthentication\b.*\b(?:rejected|unavailable|failure|failed)\b", re.IGNORECASE),
    ),
    (
        "Dependency connectivity failure",
        re.compile(r"\bdependency connectivity failure\b|\bdependency connection refused\b", re.IGNORECASE),
    ),
    (
        "Application configuration failure",
        re.compile(r"\bconfiguration\b.*\b(?:invalid|missing|not set)\b", re.IGNORECASE),
    ),
)


class Ranker:
    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.weights = weights or {
            "anomaly_strength": 0.35,
            "temporal_precedence": 0.25,
            "dependency_proximity": 0.20,
            "severity": 0.10,
            "frequency": 0.10,
        }

    def rank(
        self,
        anomalies: list[Anomaly],
        groups: list[dict],
        temporal: dict[tuple[str, str], float],
        graph,
        affected_services: list[str],
    ) -> list[Candidate]:
        candidates = []
        for anomaly in anomalies:
            service, template = anomaly.group_key
            matching = [
                group for group in groups
                if (group["service_name"], group["event_template"]) == anomaly.group_key
            ]
            if not matching:
                continue
            group = matching[0]
            severity = {
                "TRACE": 0.0, "DEBUG": 0.1, "INFO": 0.2, "WARNING": 0.5,
                "ERROR": 0.8, "CRITICAL": 1.0,
            }[group["severity"]]
            frequency = min(1.0, group["count"] / 20.0)
            precedence = temporal.get(anomaly.group_key, 0.0)
            proximity = graph.proximity(service, affected_services)
            factors = FactorScores(
                anomaly_strength=round(anomaly.strength, 3),
                temporal_precedence=round(precedence, 3),
                dependency_proximity=round(proximity, 3),
                severity=round(severity, 3),
                frequency=round(frequency, 3),
            )
            score = sum(getattr(factors, name) * weight for name, weight in self.weights.items())
            evidence = Evidence(
                event_ids=group["event_ids"],
                event_template=template,
                service_name=service,
                first_seen=group["first_seen"].isoformat(),
                count=group["count"],
                description=f"{anomaly.reason}; group has {group['count']} matching event(s)",
            )
            root_cause = infer_cause(service, template)
            candidate_id = f"{service}:{root_cause}"
            candidates.append(Candidate(
                candidate_id=candidate_id,
                service_name=service,
                root_cause=root_cause,
                score=round(score, 4),
                factors=factors,
                evidence=[evidence],
                contradictory_evidence=[],
                explanation=(
                    f"Ranked as a probable candidate because it shows {anomaly.reason}. "
                    "Dependency proximity reflects affected callers that depend on this service. "
                    "This is a heuristic, not a calibrated probability."
                ),
            ))
        return sorted(candidates, key=lambda candidate: candidate.score, reverse=True)


def infer_cause(service: str, template: str) -> str:
    text = f"{service} {template}"
    for label, pattern in CAUSE_RULES:
        if pattern.search(text):
            return label
    return f"Unclassified abnormal pattern in {service}"
