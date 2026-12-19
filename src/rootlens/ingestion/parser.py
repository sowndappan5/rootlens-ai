from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime

from rootlens.schemas.events import CanonicalEvent
from rootlens.schemas.results import ValidationIssue

SEVERITY_ALIASES = {
    "TRACE": "TRACE", "DEBUG": "DEBUG", "INFO": "INFO", "NOTICE": "INFO",
    "WARN": "WARNING", "WARNING": "WARNING", "ERROR": "ERROR",
    "ERR": "ERROR", "CRITICAL": "CRITICAL", "FATAL": "CRITICAL", "ALERT": "CRITICAL",
}
MAX_JSON_NESTING = 256


def _exceeds_json_nesting_limit(text: str) -> bool:
    depth = 0
    in_string = False
    escaped = False
    for character in text:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character in "{[":
            depth += 1
            if depth > MAX_JSON_NESTING:
                return True
        elif character in "}]":
            depth = max(0, depth - 1)
    return False


def normalize_severity(value: object) -> str:
    if value is None:
        return "INFO"
    return SEVERITY_ALIASES.get(str(value).strip().upper(), "INFO")


def parse_timestamp(value: object) -> datetime:
    if isinstance(value, datetime):
        result = value
    elif isinstance(value, (int, float)):
        result = datetime.fromtimestamp(float(value), tz=UTC)
    else:
        text = str(value).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        result = datetime.fromisoformat(text)
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def parse_template(message: str) -> str:
    template = re.sub(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F-]{27,36}\b", "<UUID>", message)
    template = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b", "<IP>", template)
    template = re.sub(r"\b0x[0-9a-fA-F]+\b", "<HEX>", template)
    template = re.sub(r"\b\d+(?:\.\d+)?\b", "<N>", template)
    return template


def normalize_record(record: dict, index: int, source: str) -> tuple[CanonicalEvent | None, ValidationIssue | None]:
    try:
        timestamp_value = record.get("timestamp") or record.get("time") or record.get("@timestamp")
        if timestamp_value is None:
            raise ValueError("missing timestamp")
        timestamp = parse_timestamp(timestamp_value)
        service = record.get("service_name") or record.get("service") or record.get("resource", {}).get("service.name")
        message = record.get("message") or record.get("msg") or record.get("body")
        if not service:
            raise ValueError("missing service_name")
        if message is None:
            raise ValueError("missing message")
        text = str(message)
        event_id = str(record.get("event_id") or record.get("id") or uuid.uuid5(uuid.NAMESPACE_DNS, f"{source}:{index}:{timestamp.isoformat()}:{text}") )
        return CanonicalEvent(
            event_id=event_id,
            timestamp=timestamp,
            service_name=str(service).strip(),
            severity=normalize_severity(record.get("severity") or record.get("level")),
            message=text,
            event_template=parse_template(text),
            trace_id=record.get("trace_id") or record.get("traceId"),
            span_id=record.get("span_id") or record.get("spanId"),
            parent_span_id=record.get("parent_span_id") or record.get("parentSpanId"),
            attributes=record.get("attributes") if isinstance(record.get("attributes"), dict) else {},
            source=source,
        ), None
    except (TypeError, ValueError, OverflowError, OSError) as exc:
        return None, ValidationIssue(index=index, code="invalid_record", message=str(exc))


def ingest_text(text: str, source: str = "uploaded") -> tuple[list[CanonicalEvent], list[ValidationIssue]]:
    stripped = text.strip()
    if not stripped:
        return [], [ValidationIssue(code="empty_input", message="The input contains no telemetry records.")]
    if _exceeds_json_nesting_limit(stripped):
        return [], [ValidationIssue(
            code="nesting_limit",
            message=f"JSON nesting exceeds the parser's safe limit of {MAX_JSON_NESTING} levels.",
        )]
    events: list[CanonicalEvent] = []
    issues: list[ValidationIssue] = []
    try:
        value = json.loads(stripped)
        records = value if isinstance(value, list) else [value]
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                issues.append(ValidationIssue(index=index, code="invalid_record", message="Record must be a JSON object"))
                continue
            event, issue = normalize_record(record, index, source)
            if event:
                events.append(event)
            if issue:
                issues.append(issue)
        return events, issues
    except RecursionError:
        return [], [ValidationIssue(
            code="nesting_limit",
            message="JSON nesting exceeds the parser's safe recursion limit.",
        )]
    except json.JSONDecodeError:
        pass

    json_line_events = True
    records = []
    for line_number, line in enumerate(stripped.splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append((line_number - 1, json.loads(line)))
        except RecursionError:
            issues.append(ValidationIssue(
                index=line_number - 1,
                code="nesting_limit",
                message="JSON nesting exceeds the parser's safe recursion limit.",
            ))
        except json.JSONDecodeError:
            json_line_events = False
            break
    if json_line_events:
        for index, record in records:
            if not isinstance(record, dict):
                issues.append(ValidationIssue(index=index, code="invalid_record", message="Record must be a JSON object"))
                continue
            event, issue = normalize_record(record, index, source)
            if event:
                events.append(event)
            if issue:
                issues.append(issue)
        return events, issues

    # Timestamp severity service message
    plain_pattern = re.compile(r"^(?P<timestamp>\S+)\s+(?P<severity>\S+)\s+(?P<service>\S+)\s+(?P<message>.+)$")
    for index, line in enumerate(stripped.splitlines()):
        if not line.strip():
            continue
        match = plain_pattern.match(line)
        if not match:
            issues.append(ValidationIssue(index=index, code="invalid_record", message="Plain-text record must match 'timestamp severity service message'"))
            continue
        event, issue = normalize_record({
            "timestamp": match["timestamp"],
            "severity": match["severity"],
            "service_name": match["service"],
            "message": match["message"],
        }, index, source)
        if event:
            events.append(event)
        if issue:
            issues.append(issue)
    return events, issues
