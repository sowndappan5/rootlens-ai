"""Load a small, source-linked incident input bundle."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


MAX_MANIFEST_BYTES = 64 * 1024
MAX_DIAGNOSTIC_BYTES = 1024 * 1024


class IncidentInputError(ValueError):
    """Raised when an incident manifest or one of its sources is invalid."""


@dataclass(frozen=True)
class DiagnosticText:
    source_reference: str
    content: str


@dataclass(frozen=True)
class Incident:
    description: str
    logs: tuple[DiagnosticText, ...]
    stack_trace: DiagnosticText | None


def load_incident(manifest_path: str | Path) -> Incident:
    """Load a JSON incident manifest and its UTF-8 diagnostic files."""
    manifest = Path(manifest_path)
    if manifest.suffix.lower() != ".json":
        raise IncidentInputError("Incident manifest must have a .json extension.")

    raw_manifest = _read_limited_file(manifest, MAX_MANIFEST_BYTES, "Incident manifest")
    try:
        payload = json.loads(raw_manifest.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise IncidentInputError("Incident manifest must be valid UTF-8.") from exc
    except json.JSONDecodeError as exc:
        raise IncidentInputError(f"Incident manifest contains invalid JSON: {exc.msg}.") from exc

    if not isinstance(payload, dict):
        raise IncidentInputError("Incident manifest must contain a JSON object.")

    allowed_fields = {"description", "logs", "stack_trace_file"}
    unknown_fields = set(payload) - allowed_fields
    if unknown_fields:
        names = ", ".join(sorted(unknown_fields))
        raise IncidentInputError(f"Unsupported incident manifest field(s): {names}.")

    description = payload.get("description")
    if not isinstance(description, str) or not description.strip():
        raise IncidentInputError("Incident description must be a non-empty string.")

    log_references = payload.get("logs", [])
    if not isinstance(log_references, list):
        raise IncidentInputError("'logs' must be a list of .log file paths.")

    root = manifest.parent.resolve()
    logs = tuple(
        _load_diagnostic(root, reference, ".log", f"Log file at index {index}")
        for index, reference in enumerate(log_references)
    )

    stack_trace_reference = payload.get("stack_trace_file")
    stack_trace = None
    if stack_trace_reference is not None:
        stack_trace = _load_diagnostic(
            root, stack_trace_reference, ".txt", "Stack-trace file"
        )

    return Incident(description=description, logs=logs, stack_trace=stack_trace)


def _load_diagnostic(
    root: Path, reference: Any, expected_extension: str, label: str
) -> DiagnosticText:
    if not isinstance(reference, str) or not reference.strip():
        raise IncidentInputError(f"{label} must be a non-empty relative file path.")

    relative_path = Path(reference)
    if relative_path.is_absolute():
        raise IncidentInputError(f"{label} must be relative to the incident manifest.")

    source_path = (root / relative_path).resolve()
    try:
        source_path.relative_to(root)
    except ValueError as exc:
        raise IncidentInputError(f"{label} must stay within the manifest directory.") from exc

    if source_path.suffix.lower() != expected_extension:
        raise IncidentInputError(f"{label} must have a {expected_extension} extension.")

    raw_content = _read_limited_file(source_path, MAX_DIAGNOSTIC_BYTES, label)
    try:
        content = raw_content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise IncidentInputError(f"{label} must be valid UTF-8 text.") from exc

    return DiagnosticText(source_reference=relative_path.as_posix(), content=content)


def _read_limited_file(path: Path, max_bytes: int, label: str) -> bytes:
    try:
        with path.open("rb") as source:
            content = source.read(max_bytes + 1)
    except OSError as exc:
        message = exc.strerror or str(exc)
        raise IncidentInputError(
            f"Cannot read {label.lower()} '{path}': {message}."
        ) from exc

    if len(content) > max_bytes:
        raise IncidentInputError(f"{label} exceeds the {max_bytes}-byte limit.")
    if not content:
        raise IncidentInputError(f"{label} must not be empty.")
    return content
