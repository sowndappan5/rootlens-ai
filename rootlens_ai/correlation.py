"""Deterministic links between evidence records with shared request or trace IDs."""

import re
from itertools import combinations
from typing import Literal, TypedDict

from rootlens_ai.evidence import EvidenceRecord


_IDENTIFIER_PATTERN = re.compile(
    r"\b(?P<kind>request|trace)[_ -]?id\b"
    r"\s*[=:]\s*[\"']?"
    r"(?P<value>[A-Za-z0-9](?:[A-Za-z0-9._:/-]*[A-Za-z0-9])?)",
    re.IGNORECASE,
)


class EvidenceCorrelation(TypedDict):
    correlation_id: str
    evidence_ids: list[str]
    identifier_type: Literal["request_id", "trace_id"]
    identifier_value: str
    strength: Literal["shared_identifier"]
    reason: str


def correlate_evidence(
    records: list[EvidenceRecord],
) -> list[EvidenceCorrelation]:
    """Link runtime observations sharing an explicit request or trace ID."""
    matches: dict[tuple[str, str], list[str]] = {}
    for record in records:
        if record["source_type"] not in {"log", "stack_trace"}:
            continue
        for match in _IDENTIFIER_PATTERN.finditer(record["raw_text"]):
            identifier_type = f"{match.group('kind').lower()}_id"
            identifier_value = match.group("value")
            key = (identifier_type, identifier_value)
            evidence_ids = matches.setdefault(key, [])
            if record["evidence_id"] not in evidence_ids:
                evidence_ids.append(record["evidence_id"])

    correlations: list[EvidenceCorrelation] = []
    for (identifier_type, identifier_value), evidence_ids in sorted(matches.items()):
        if len(evidence_ids) < 2:
            continue
        for left_id, right_id in combinations(sorted(evidence_ids), 2):
            correlations.append(
                {
                    "correlation_id": f"correlation-{len(correlations) + 1:03d}",
                    "evidence_ids": [left_id, right_id],
                    "identifier_type": identifier_type,
                    "identifier_value": identifier_value,
                    "strength": "shared_identifier",
                    "reason": (
                        f"Both observations contain the same {identifier_type} "
                        f"'{identifier_value}'. This link does not establish cause."
                    ),
                }
            )

    return correlations
