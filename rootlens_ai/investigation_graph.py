"""Combine the log and stack-trace agents in one LangGraph workflow."""

from typing import NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph

from rootlens_ai.evidence import EvidenceRecord, build_evidence
from rootlens_ai.log_analyzer import analyze_log_text
from rootlens_ai.stack_trace_analyzer import StackTraceState, analyze_stack_trace


class InvestigationState(TypedDict):
    log_text: NotRequired[str | None]
    log_source_reference: NotRequired[str | None]
    stack_trace_text: NotRequired[str | None]
    stack_trace_source_reference: NotRequired[str | None]
    log_analysis: NotRequired[dict[str, list[str]] | None]
    stack_trace_analysis: NotRequired[StackTraceState | None]
    evidence: NotRequired[list[EvidenceRecord]]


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


def _build_evidence(state: InvestigationState) -> dict[str, list[EvidenceRecord]]:
    log_analysis = state.get("log_analysis")
    return {
        "evidence": build_evidence(
            log_text=state.get("log_text"),
            log_errors=log_analysis["errors"] if log_analysis else None,
            log_source_reference=state.get("log_source_reference"),
            stack_trace=state.get("stack_trace_analysis"),
            stack_trace_source_reference=state.get("stack_trace_source_reference"),
        )
    }


_builder = StateGraph(InvestigationState)
_builder.add_node("log_analyzer", _run_log_analyzer)
_builder.add_node("stack_trace_analyzer", _run_stack_trace_analyzer)
_builder.add_node("build_evidence", _build_evidence)
_builder.add_edge(START, "log_analyzer")
_builder.add_edge(START, "stack_trace_analyzer")
_builder.add_edge(["log_analyzer", "stack_trace_analyzer"], "build_evidence")
_builder.add_edge("build_evidence", END)
investigation_graph = _builder.compile()


def analyze_incident(
    log_text: str | None = None,
    stack_trace_text: str | None = None,
    log_source_reference: str | None = None,
    stack_trace_source_reference: str | None = None,
) -> InvestigationState:
    """Run each specialist for the input it was given."""
    return investigation_graph.invoke(
        {
            "log_text": log_text,
            "log_source_reference": log_source_reference,
            "stack_trace_text": stack_trace_text,
            "stack_trace_source_reference": stack_trace_source_reference,
        }
    )
