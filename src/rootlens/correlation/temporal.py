from __future__ import annotations

from datetime import timedelta


def correlate(groups: list[dict], window_seconds: int = 300) -> dict[tuple[str, str], float]:
    """Return temporal precedence scores relative to the earliest abnormal group."""
    if not groups:
        return {}
    earliest = min(group["first_seen"] for group in groups)
    window = timedelta(seconds=window_seconds)
    scores: dict[tuple[str, str], float] = {}
    for group in groups:
        delay = group["first_seen"] - earliest
        scores[(group["service_name"], group["event_template"])] = (
            1.0 if delay <= timedelta(0) else max(0.0, 1.0 - delay / window)
        )
    return scores
