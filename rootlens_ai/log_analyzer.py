"""A small LangGraph agent that returns log lines marked as errors."""

import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


_ERROR_MARKER = re.compile(r"\b(?:ERROR|FATAL|CRITICAL)\b", re.IGNORECASE)


class LogAnalysisState(TypedDict):
    log_text: str
    errors: list[str]


def _find_error_lines(state: LogAnalysisState) -> dict[str, list[str]]:
    return {
        "errors": [
            line for line in state["log_text"].splitlines()
            if _ERROR_MARKER.search(line)
        ]
    }


_builder = StateGraph(LogAnalysisState)
_builder.add_node("find_errors", _find_error_lines)
_builder.add_edge(START, "find_errors")
_builder.add_edge("find_errors", END)
log_analyzer = _builder.compile()


def analyze_log_text(log_text: str) -> dict[str, list[str]]:
    """Return original log lines marked ERROR, FATAL, or CRITICAL."""
    state = log_analyzer.invoke({"log_text": log_text})
    return {"errors": state["errors"]}
