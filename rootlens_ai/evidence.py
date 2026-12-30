"""Common source-linked evidence records for an investigation."""

import re
from typing import Literal, TypedDict

from rootlens_ai.stack_trace_analyzer import StackTraceState


_LOG_TIMESTAMP = re.compile(
    r"^\s*(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}"
    r"(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"
)


class EvidenceRecord(TypedDict):
    evidence_id: str
    source_type: Literal["log", "stack_trace", "code", "database", "network"]
    source_reference: str
    location: str
    timestamp: str | None
    record_type: Literal["observation", "interpretation"]
    content: str
    raw_text: str


def validate_evidence(records: list[EvidenceRecord]) -> None:
    seen_ids: set[str] = set()
    for record in records:
        evidence_id = record["evidence_id"]
        if not evidence_id or evidence_id in seen_ids:
            raise ValueError("Evidence IDs must be present and unique.")
        if record["source_type"] not in {
            "log",
            "stack_trace",
            "code",
            "database",
            "network",
        }:
            raise ValueError(f"Unsupported evidence source: {record['source_type']}.")
        if record["record_type"] not in {"observation", "interpretation"}:
            raise ValueError(f"Unsupported evidence type: {record['record_type']}.")
        if not record["source_reference"] or not record["location"]:
            raise ValueError("Evidence must include a source reference and location.")
        if not record["content"] or not record["raw_text"]:
            raise ValueError("Evidence must include extracted content and original text.")
        seen_ids.add(evidence_id)


def build_evidence(
    log_text: str | None,
    log_errors: list[str] | None,
    log_source_reference: str | None,
    stack_trace: StackTraceState | None,
    stack_trace_source_reference: str | None,
) -> list[EvidenceRecord]:
    records: list[EvidenceRecord] = []

    if log_text is not None and log_errors is not None:
        error_lines = set(log_errors)
        source_reference = log_source_reference or "provided log text"
        for line_number, line in enumerate(log_text.splitlines(), start=1):
            if line not in error_lines:
                continue
            timestamp_match = _LOG_TIMESTAMP.match(line)
            records.append(
                {
                    "evidence_id": f"evidence-{len(records) + 1:03d}",
                    "source_type": "log",
                    "source_reference": source_reference,
                    "location": f"line:{line_number}",
                    "timestamp": timestamp_match.group(1) if timestamp_match else None,
                    "record_type": "observation",
                    "content": line,
                    "raw_text": line,
                }
            )

    if stack_trace is not None:
        source_reference = stack_trace_source_reference or "provided stack-trace text"
        trace_lines = stack_trace["trace_text"].splitlines()
        exception_type = stack_trace["exception_type"]
        if exception_type is not None:
            message = stack_trace["message"] or ""
            content = f"{exception_type}: {message}" if message else exception_type
            exception_line = len(trace_lines)
            while exception_line and not trace_lines[exception_line - 1].strip():
                exception_line -= 1
            raw_text = trace_lines[exception_line - 1] if exception_line else content
            records.append(
                {
                    "evidence_id": f"evidence-{len(records) + 1:03d}",
                    "source_type": "stack_trace",
                    "source_reference": source_reference,
                    "location": f"line:{exception_line}",
                    "timestamp": None,
                    "record_type": "observation",
                    "content": content,
                    "raw_text": raw_text,
                }
            )

        for frame in stack_trace["frames"]:
            trace_line = frame["trace_line"]
            raw_text = trace_lines[trace_line - 1]
            function = f" in {frame['function']}" if frame["function"] else ""
            records.append(
                {
                    "evidence_id": f"evidence-{len(records) + 1:03d}",
                    "source_type": "stack_trace",
                    "source_reference": source_reference,
                    "location": f"line:{trace_line}",
                    "timestamp": None,
                    "record_type": "observation",
                    "content": f"{frame['file']}:{frame['line']}{function}",
                    "raw_text": raw_text,
                }
            )

    validate_evidence(records)
    return records
