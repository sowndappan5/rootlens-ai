"""Combine the log and stack-trace agents in one LangGraph workflow."""

from typing import NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph

from rootlens_ai.log_analyzer import analyze_log_text
from rootlens_ai.stack_trace_analyzer import StackTraceState, analyze_stack_trace


class InvestigationState(TypedDict):
    log_text: NotRequired[str | None]
    stack_trace_text: NotRequired[str | None]
    log_analysis: NotRequired[dict[str, list[str]] | None]
    stack_trace_analysis: NotRequired[StackTraceState | None]


def _run_log_analyzer(
    state: InvestigationState,
) -> dict[str, dict[str, list[str]] | None]:
    log_text = state.get("log_text")
    if log_text is None:
        return {"log_analysis": None}
    return {"log_analysis": analyze_log_text(log_text)}


def _run_stack_trace_analyzer(
    state: InvestigationState,
) -> dict[str, StackTraceState | None]:
    trace_text = state.get("stack_trace_text")
    if trace_text is None:
        return {"stack_trace_analysis": None}
    return {"stack_trace_analysis": analyze_stack_trace(trace_text)}


_builder = StateGraph(InvestigationState)
_builder.add_node("log_analyzer", _run_log_analyzer)
_builder.add_node("stack_trace_analyzer", _run_stack_trace_analyzer)
_builder.add_edge(START, "log_analyzer")
_builder.add_edge(START, "stack_trace_analyzer")
_builder.add_edge(["log_analyzer", "stack_trace_analyzer"], END)
investigation_graph = _builder.compile()


def analyze_incident(
    log_text: str | None = None,
    stack_trace_text: str | None = None,
) -> InvestigationState:
    """Run each specialist for the input it was given."""
    return investigation_graph.invoke(
        {
            "log_text": log_text,
            "stack_trace_text": stack_trace_text,
        }
    )
