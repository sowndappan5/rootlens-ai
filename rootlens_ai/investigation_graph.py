"""Combine the log and stack-trace agents in one LangGraph workflow."""

from typing import NotRequired, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from rootlens_ai.evidence import EvidenceRecord, build_evidence
from rootlens_ai.log_analyzer import analyze_log_text
from rootlens_ai.stack_trace_analyzer import StackTraceState, analyze_stack_trace
from rootlens_ai.supervisor import (
    SOURCE_NAMES,
    SourceName,
    SourceRequest,
    build_supervisor_node,
)


class InvestigationState(TypedDict):
    log_text: NotRequired[str | None]
    log_source_reference: NotRequired[str | None]
    stack_trace_text: NotRequired[str | None]
    stack_trace_source_reference: NotRequired[str | None]
    log_analysis: NotRequired[dict[str, list[str]] | None]
    stack_trace_analysis: NotRequired[StackTraceState | None]
    evidence: NotRequired[list[EvidenceRecord]]
    available_sources: NotRequired[list[SourceName]]
    supervisor_decision: NotRequired[dict[str, object]]
    source_request: NotRequired[SourceRequest]
    status: NotRequired[str]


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


def _route_supervisor(state: InvestigationState) -> str:
    action = state["supervisor_decision"]["next_action"]
    return "source_request" if action in SOURCE_NAMES else "finish"


def _make_source_request(state: InvestigationState) -> dict[str, object]:
    decision = state["supervisor_decision"]
    return {
        "status": "source_requested",
        "source_request": {
            "source": decision["next_action"],
            "reason": decision["reason"],
            "evidence_ids": decision["evidence_ids"],
        },
    }


def _finish_supervision(state: InvestigationState) -> dict[str, str]:
    action = state["supervisor_decision"]["next_action"]
    statuses = {
        "hypothesis": "ready_for_hypothesis",
        "request_input": "needs_input",
        "stop": "stopped",
    }
    return {"status": statuses[action]}


def build_investigation_graph(
    supervisor_model: BaseChatModel | None = None,
):
    builder = StateGraph(InvestigationState)
    builder.add_node("log_analyzer", _run_log_analyzer)
    builder.add_node("stack_trace_analyzer", _run_stack_trace_analyzer)
    builder.add_node("build_evidence", _build_evidence)
    builder.add_edge(START, "log_analyzer")
    builder.add_edge(START, "stack_trace_analyzer")
    builder.add_edge(["log_analyzer", "stack_trace_analyzer"], "build_evidence")

    if supervisor_model is None:
        builder.add_edge("build_evidence", END)
    else:
        builder.add_node("supervisor", build_supervisor_node(supervisor_model))
        builder.add_node("source_request", _make_source_request)
        builder.add_node("finish", _finish_supervision)
        builder.add_edge("build_evidence", "supervisor")
        builder.add_conditional_edges(
            "supervisor",
            _route_supervisor,
            {
                "source_request": "source_request",
                "finish": "finish",
            },
        )
        builder.add_edge("source_request", END)
        builder.add_edge("finish", END)

    return builder.compile()


investigation_graph = build_investigation_graph()


def analyze_incident(
    log_text: str | None = None,
    stack_trace_text: str | None = None,
    log_source_reference: str | None = None,
    stack_trace_source_reference: str | None = None,
    available_sources: list[SourceName] | None = None,
    supervisor_model: BaseChatModel | None = None,
) -> InvestigationState:
    """Run analyzers and, when configured, route the next investigation step."""
    graph = (
        investigation_graph
        if supervisor_model is None
        else build_investigation_graph(supervisor_model)
    )
    return graph.invoke(
        {
            "log_text": log_text,
            "log_source_reference": log_source_reference,
            "stack_trace_text": stack_trace_text,
            "stack_trace_source_reference": stack_trace_source_reference,
            "available_sources": available_sources or [],
        }
    )
