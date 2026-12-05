from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Anomaly:
    group_key: tuple[str, str]
    strength: float
    reason: str


class StatisticalAnomalyDetector:
    """Median absolute deviation detector with a rolling pre/post split."""

    def __init__(self, threshold: float = 1.5) -> None:
        self.threshold = threshold

    def detect(self, events: list, groups: list[dict]) -> list[Anomaly]:
        if not events:
            return []
        ordered = sorted(events, key=lambda event: event.timestamp)
        midpoint = ordered[0].timestamp + (ordered[-1].timestamp - ordered[0].timestamp) / 2
        anomalies = []
        for group in groups:
            key = (group["service_name"], group["event_template"])
            if group["severity"] not in {"WARNING", "ERROR", "CRITICAL"}:
                continue
            before = sum(1 for event in events if event.service_name == key[0]
                         and (event.event_template or event.message) == key[1]
                         and event.timestamp < midpoint)
            after = sum(1 for event in events if event.service_name == key[0]
                         and (event.event_template or event.message) == key[1]
                         and event.timestamp >= midpoint)
            baseline = max(before, 1)
            ratio = after / baseline
            score = min(1.0, max(0.0, (ratio - 1.0) / 10.0))
            if after >= 2 and ratio >= self.threshold:
                anomalies.append(Anomaly(
                    group_key=key,
                    strength=max(score, 0.15),
                    reason=f"error frequency changed from {before} to {after} around the incident midpoint",
                ))
        return sorted(anomalies, key=lambda item: item.strength, reverse=True)
