"""Deterministic links between evidence records with shared request or trace IDs."""

import re
from datetime import datetime
from itertools import combinations
from typing import Literal, TypedDict

from rootlens_ai.evidence import EvidenceRecord, validate_evidence

_IDENTIFIER_PATTERN = re.compile(
    r"\b(?P<kind>request|trace)[_ -]?id\b"
    r"\s*[=:]\s*[\"']?"
    r"(?P<value>[A-Za-z0-9](?:[A-Za-z0-9._:/-]*[A-Za-z0-9])?)",
    re.IGNORECASE,
)
_SERVICE_PATTERN = re.compile(
    r"\bservice(?:_name|\.name)?\b[\"']?\s*[=:]\s*[\"']?"
    r"(?P<value>[A-Za-z0-9][A-Za-z0-9_.-]*)",
    re.IGNORECASE,
)


class CorrelatedEvidenceContext(TypedDict):
    evidence_id: str
    service_names: list[str]
    timestamp: str | None


class EvidenceCorrelation(TypedDict):
    correlation_id: str
    evidence_ids: list[str]
    identifier_type: Literal["request_id", "trace_id"] | None
    identifier_value: str | None
    evidence_context: list[CorrelatedEvidenceContext]
    strength: Literal["shared_identifier", "time_proximity"]
    time_delta_seconds: float | None
    reason: str


def _evidence_context(
    records: list[EvidenceRecord],
) -> list[CorrelatedEvidenceContext]:
    return [
        {
            "evidence_id": record["evidence_id"],
            "service_names": sorted(
                {
                    match.group("value")
                    for match in _SERVICE_PATTERN.finditer(record["raw_text"])
                },
                key=str.casefold,
            ),
            "timestamp": record["timestamp"],
        }
        for record in records
    ]


def _parse_timestamp(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _within_incident_window(
    timestamp: datetime,
    start: datetime | None,
    end: datetime | None,
) -> bool:
    try:
        return (start is None or timestamp >= start) and (
            end is None or timestamp <= end
        )
    except TypeError:
        return False


def correlate_evidence(
    records: list[EvidenceRecord],
    time_window_seconds: int = 60,
    incident_start: str | None = None,
    incident_end: str | None = None,
) -> list[EvidenceCorrelation]:
    """Create strong identifier links and weaker bounded log-time associations."""
    validate_evidence(records)
    if not 0 <= time_window_seconds <= 300:
        raise ValueError("time_window_seconds must be between 0 and 300.")

    start = _parse_timestamp(incident_start)
    end = _parse_timestamp(incident_end)
    if incident_start is not None and start is None:
        raise ValueError("incident_start must be an ISO-8601 datetime.")
    if incident_end is not None and end is None:
        raise ValueError("incident_end must be an ISO-8601 datetime.")
    if start is not None and end is not None:
        try:
            if start > end:
                raise ValueError("incident_start must not be after incident_end.")
        except TypeError as error:
            raise ValueError(
                "Incident window endpoints must both include a timezone "
                "or both omit it."
            ) from error

    matches: dict[tuple[str, str], list[str]] = {}
    records_by_id = {record["evidence_id"]: record for record in records}
    for record in records:
        if record["source_type"] not in {
            "log",
            "stack_trace",
            "database",
            "network",
        }:
            continue
        for match in _IDENTIFIER_PATTERN.finditer(record["raw_text"]):
            identifier_type = f"{match.group('kind').lower()}_id"
            identifier_value = match.group("value")
            key = (identifier_type, identifier_value)
            evidence_ids = matches.setdefault(key, [])
            if record["evidence_id"] not in evidence_ids:
                evidence_ids.append(record["evidence_id"])

    correlations: list[EvidenceCorrelation] = []
    strong_pairs: set[tuple[str, str]] = set()
    for (identifier_type, identifier_value), evidence_ids in sorted(matches.items()):
        if len(evidence_ids) < 2:
            continue
        for left_id, right_id in combinations(sorted(evidence_ids), 2):
            pair = (left_id, right_id)
            strong_pairs.add(pair)
            correlations.append(
                {
                    "correlation_id": f"correlation-{len(correlations) + 1:03d}",
                    "evidence_ids": list(pair),
                    "identifier_type": identifier_type,
                    "identifier_value": identifier_value,
                    "evidence_context": _evidence_context(
                        [records_by_id[evidence_id] for evidence_id in pair]
                    ),
                    "strength": "shared_identifier",
                    "time_delta_seconds": None,
                    "reason": (
                        f"Both observations contain the same {identifier_type} "
                        f"'{identifier_value}'. This link does not establish cause."
                    ),
                }
            )

    if time_window_seconds:
        timestamped_logs: list[tuple[EvidenceRecord, datetime]] = []
        for record in records:
            if record["source_type"] != "log":
                continue
            timestamp = _parse_timestamp(record["timestamp"])
            if timestamp is not None and _within_incident_window(
                timestamp,
                start,
                end,
            ):
                timestamped_logs.append((record, timestamp))

        candidates: list[
            tuple[float, str, str, EvidenceRecord, EvidenceRecord]
        ] = []
        for (left, left_time), (right, right_time) in combinations(
            timestamped_logs,
            2,
        ):
            if left["source_reference"] != right["source_reference"]:
                continue
            pair = tuple(sorted((left["evidence_id"], right["evidence_id"])))
            if pair in strong_pairs:
                continue
            try:
                delta = abs((left_time - right_time).total_seconds())
            except TypeError:
                continue
            if delta <= time_window_seconds:
                candidates.append((delta, pair[0], pair[1], left, right))

        for delta, left_id, right_id, _, _ in sorted(candidates):
            correlations.append(
                {
                    "correlation_id": f"correlation-{len(correlations) + 1:03d}",
                    "evidence_ids": [left_id, right_id],
                    "identifier_type": None,
                    "identifier_value": None,
                    "evidence_context": _evidence_context(
                        [records_by_id[left_id], records_by_id[right_id]]
                    ),
                    "strength": "time_proximity",
                    "time_delta_seconds": delta,
                    "reason": (
                        f"These log observations are {delta:g} seconds apart in "
                        "the same source. This is a weak temporal association, "
                        "not evidence that one caused the other."
                    ),
                }
            )

    return correlations
