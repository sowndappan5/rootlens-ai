"""A small LangGraph agent that extracts details from a Python traceback."""

import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


_FRAME_PATTERN = re.compile(
    r'^\s*File "(?P<file>.+?)", line (?P<line>\d+)'
    r'(?:, in (?P<function>.+))?$'
)
_EXCEPTION_PATTERN = re.compile(
    r"^(?P<type>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)"
    r"(?::\s*(?P<message>.*))?$"
)


class StackTraceFrame(TypedDict):
    file: str
    line: int
    function: str | None
    trace_line: int


class StackTraceDetails(TypedDict):
    exception_type: str | None
    message: str | None
    frames: list[StackTraceFrame]


class StackTraceState(TypedDict):
    trace_text: str
    exception_type: str | None
    message: str | None
    frames: list[StackTraceFrame]


def _extract_details(
    state: StackTraceState,
) -> StackTraceDetails:
    trace_text = state["trace_text"]
    lines = trace_text.splitlines()
    frames: list[StackTraceFrame] = []

    for trace_line, line in enumerate(lines, start=1):
        match = _FRAME_PATTERN.match(line)
        if match:
            frames.append(
                {
                    "file": match.group("file"),
                    "line": int(match.group("line")),
                    "function": match.group("function"),
                    "trace_line": trace_line,
                }
            )

    last_line = next((line.strip() for line in reversed(lines) if line.strip()), "")
    exception = _EXCEPTION_PATTERN.match(last_line)
    if exception:
        exception_type = exception.group("type")
        message = exception.group("message") or ""
    else:
        exception_type = None
        message = None

    return {
        "exception_type": exception_type,
        "message": message,
        "frames": frames,
    }


_builder = StateGraph(StackTraceState)
_builder.add_node("extract_details", _extract_details)
_builder.add_edge(START, "extract_details")
_builder.add_edge("extract_details", END)
stack_trace_analyzer = _builder.compile()


def analyze_stack_trace(trace_text: str) -> StackTraceState:
    """Return exception details, frames, and the original traceback text."""
    state = stack_trace_analyzer.invoke({"trace_text": trace_text})
    return {
        "exception_type": state.get("exception_type"),
        "message": state.get("message"),
        "frames": state.get("frames", []),
        "trace_text": trace_text,
    }
