from __future__ import annotations

from collections import defaultdict

from rootlens.schemas.events import CanonicalEvent


def aggregate_events(events: list[CanonicalEvent]) -> list[dict]:
    groups: dict[tuple[str, str], list[CanonicalEvent]] = defaultdict(list)
    for event in events:
        key = (event.service_name, event.event_template or event.message)
        groups[key].append(event)
    result = []
    for (service, template), items in groups.items():
        items.sort(key=lambda item: item.timestamp)
        result.append({
            "service_name": service,
            "event_template": template,
            "count": len(items),
            "severity": max((item.severity for item in items), key=severity_rank),
            "first_seen": items[0].timestamp,
            "last_seen": items[-1].timestamp,
            "event_ids": [item.event_id for item in items],
        })
    return sorted(result, key=lambda group: (group["first_seen"], group["service_name"]))


def severity_rank(value: str) -> int:
    return {"TRACE": 0, "DEBUG": 1, "INFO": 2, "WARNING": 3, "ERROR": 4, "CRITICAL": 5}.get(value, 2)
