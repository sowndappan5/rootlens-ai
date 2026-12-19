from datetime import UTC, datetime, timedelta

from rootlens.anomaly_detection.detector import StatisticalAnomalyDetector
from rootlens.schemas.events import CanonicalEvent

START = datetime(2026, 1, 1, tzinfo=UTC)


def event(index: int, second: int, service: str, message: str) -> CanonicalEvent:
    return CanonicalEvent(
        event_id=f"{service}-{index}",
        timestamp=START + timedelta(seconds=second),
        service_name=service,
        severity="ERROR",
        message=message,
        event_template=message,
    )


def detect(events: list[CanonicalEvent]):
    groups = []
    seen = set()
    for item in events:
        key = (item.service_name, item.event_template)
        if key in seen:
            continue
        seen.add(key)
        members = [candidate for candidate in events if (candidate.service_name, candidate.event_template) == key]
        groups.append({
            "service_name": key[0],
            "event_template": key[1],
            "severity": "ERROR",
            "count": len(members),
            "event_ids": [member.event_id for member in members],
        })
    return StatisticalAnomalyDetector().detect(events, groups)


def test_stable_background_error_rate_is_not_an_anomaly():
    events = [event(i, i * 30, "worker", "steady retry failed") for i in range(8)]
    assert detect(events) == []


def test_sustained_error_burst_is_detected_with_mad_reason():
    events = [event(i, i * 30, "worker", "steady retry failed") for i in range(8)]
    events.extend(event(100 + i, 125 + i * 5, "database", "new connection lease rejected") for i in range(18))
    anomalies = detect(events)
    assert [item.group_key[0] for item in anomalies] == ["database"]
    assert 0 < anomalies[0].strength <= 1
    assert "MAD" in anomalies[0].reason


def test_simultaneous_bursts_are_both_retained():
    events = [event(i, i * 30, "worker", "steady retry failed") for i in range(8)]
    events.extend(event(100 + i, 125 + i * 5, "cache", "cache write rejected") for i in range(18))
    events.extend(event(200 + i, 126 + i * 5, "payment", "provider response late") for i in range(18))
    assert {item.group_key[0] for item in detect(events)} == {"cache", "payment"}


def test_sparse_events_and_short_observation_window_abstain():
    sparse = [event(i, 125, "worker", "isolated error") for i in range(2)]
    short = [event(i, i * 5, "worker", "short incident") for i in range(10)]
    assert detect(sparse) == []
    assert detect(short) == []


def test_long_time_span_uses_bounded_adaptive_bins():
    events = [
        event(0, 0, "anchor", "collection started"),
        event(1, 100, "database", "new connection lease rejected"),
        event(2, 101, "database", "new connection lease rejected"),
        event(3, 102, "database", "new connection lease rejected"),
        event(4, 365 * 24 * 60 * 60, "anchor", "collection ended"),
    ]
    anomalies = StatisticalAnomalyDetector(maximum_bins=100).detect(
        events,
        [{
            "service_name": "database",
            "event_template": "new connection lease rejected",
            "severity": "ERROR",
            "count": 3,
        }],
    )
    assert len(anomalies) == 1
    assert "s bin exceeded" in anomalies[0].reason
