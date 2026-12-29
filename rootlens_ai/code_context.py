"""Read bounded source excerpts for stack-trace frames under an approved root."""

from pathlib import Path
from typing import Literal, TypedDict

from rootlens_ai.stack_trace_analyzer import StackTraceFrame


class CodeContextItem(TypedDict):
    frame_file: str
    frame_line: int
    status: Literal["resolved", "unresolved", "rejected"]
    source_reference: str | None
    location: str
    code: str | None
    reason: str | None


def analyze_code_context(
    frames: list[StackTraceFrame],
    source_root: str | Path,
    context_lines: int = 2,
) -> list[CodeContextItem]:
    """Resolve traceback frames and return bounded excerpts from source files."""
    if context_lines < 0 or context_lines > 10:
        raise ValueError("context_lines must be between 0 and 10.")
    if not str(source_root).strip():
        raise ValueError("source_root must not be empty.")

    root = Path(source_root).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(f"Source root is not a directory: {root}")

    results: list[CodeContextItem] = []
    for frame in frames:
        frame_path = Path(frame["file"])
        candidate = frame_path if frame_path.is_absolute() else root / frame_path
        resolved = candidate.resolve(strict=False)
        if not resolved.is_relative_to(root):
            results.append(
                {
                    "frame_file": frame["file"],
                    "frame_line": frame["line"],
                    "status": "rejected",
                    "source_reference": None,
                    "location": f"line:{frame['line']}",
                    "code": None,
                    "reason": "Frame path is outside the approved source root.",
                }
            )
            continue

        if not resolved.is_file():
            results.append(
                {
                    "frame_file": frame["file"],
                    "frame_line": frame["line"],
                    "status": "unresolved",
                    "source_reference": resolved.relative_to(root).as_posix(),
                    "location": f"line:{frame['line']}",
                    "code": None,
                    "reason": "Source file was not found.",
                }
            )
            continue

        frame_line = frame["line"]
        if frame_line < 1:
            results.append(
                {
                    "frame_file": frame["file"],
                    "frame_line": frame_line,
                    "status": "unresolved",
                    "source_reference": resolved.relative_to(root).as_posix(),
                    "location": f"line:{frame_line}",
                    "code": None,
                    "reason": "Frame line must be greater than zero.",
                }
            )
            continue

        start_line = max(1, frame_line - context_lines)
        end_line = frame_line + context_lines
        excerpt: list[str] = []
        excerpt_end_line = start_line - 1
        with resolved.open("r", encoding="utf-8") as source_file:
            for line_number, line in enumerate(source_file, start=1):
                if line_number > end_line:
                    break
                if line_number >= start_line:
                    excerpt.append(f"{line_number}: {line.rstrip()}")
                    excerpt_end_line = line_number

        if excerpt_end_line < frame_line:
            results.append(
                {
                    "frame_file": frame["file"],
                    "frame_line": frame_line,
                    "status": "unresolved",
                    "source_reference": resolved.relative_to(root).as_posix(),
                    "location": f"line:{frame_line}",
                    "code": None,
                    "reason": "Frame line is beyond the end of the source file.",
                }
            )
            continue

        results.append(
            {
                "frame_file": frame["file"],
                "frame_line": frame_line,
                "status": "resolved",
                "source_reference": resolved.relative_to(root).as_posix(),
                "location": f"lines:{start_line}-{excerpt_end_line}",
                "code": "\n".join(excerpt),
                "reason": None,
            }
        )

    return results
