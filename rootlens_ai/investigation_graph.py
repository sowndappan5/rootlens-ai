"""Combine the log and stack-trace agents in one LangGraph workflow."""

from pathlib import Path
from typing import NotRequired, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from rootlens_ai.code_context import CodeContextItem, analyze_code_context
from rootlens_ai.evidence import EvidenceRecord, build_evidence, validate_evidence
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
    code_context: NotRequired[list[CodeContextItem]]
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


def _route_supervisor(
    state: InvestigationState,
    source_root: str | Path | None,
) -> str:
    action = state["supervisor_decision"]["next_action"]
    if action == "code" and source_root is not None:
        return "code_context"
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


def _run_code_context(
    state: InvestigationState,
    source_root: str | Path,
) -> dict[str, object]:
    trace = state.get("stack_trace_analysis")
    frames = trace["frames"] if trace else []
    code_context = analyze_code_context(frames, source_root)
    evidence = list(state.get("evidence", []))
    for item in code_context:
        if item["status"] != "resolved":
            continue
        source_reference = item["source_reference"]
        code = item["code"]
        if source_reference is None or code is None:
            raise ValueError("Resolved code context must include source and code.")
        evidence.append(
            {
                "evidence_id": f"evidence-{len(evidence) + 1:03d}",
                "source_type": "code",
                "source_reference": source_reference,
                "location": item["location"],
                "timestamp": None,
                "record_type": "observation",
                "content": code,
                "raw_text": code,
            }
        )
    validate_evidence(evidence)
    status = (
        "code_context_ready"
        if any(item["status"] == "resolved" for item in code_context)
        else "code_context_unresolved"
    )
    return {"code_context": code_context, "evidence": evidence, "status": status}


def build_investigation_graph(
    supervisor_model: BaseChatModel | None = None,
    source_root: str | Path | None = None,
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
        if source_root is not None:
            builder.add_node(
                "code_context",
                lambda state: _run_code_context(state, source_root),
            )
        builder.add_edge("build_evidence", "supervisor")
        route_map = {
            "source_request": "source_request",
            "finish": "finish",
        }
        if source_root is not None:
            route_map["code_context"] = "code_context"
        builder.add_conditional_edges(
            "supervisor",
            lambda state: _route_supervisor(state, source_root),
            route_map,
        )
        builder.add_edge("source_request", END)
        builder.add_edge("finish", END)
        if source_root is not None:
            builder.add_edge("code_context", END)

    return builder.compile()


investigation_graph = build_investigation_graph()


def get_investigation_graph_mermaid(
    supervisor_model: BaseChatModel,
    source_root: str | Path | None = None,
) -> str:
    """Return Mermaid source for the configured LangGraph without running it."""
    graph = build_investigation_graph(supervisor_model, source_root)
    return graph.get_graph().draw_mermaid()


def analyze_incident(
    log_text: str | None = None,
    stack_trace_text: str | None = None,
    log_source_reference: str | None = None,
    stack_trace_source_reference: str | None = None,
    available_sources: list[SourceName] | None = None,
    supervisor_model: BaseChatModel | None = None,
    source_root: str | Path | None = None,
) -> InvestigationState:
    """Run analyzers and, when configured, route the next investigation step."""
    if "code" in (available_sources or []) and source_root is None:
        raise ValueError("A source_root is required to enable the code source.")
    graph = (
        investigation_graph
        if supervisor_model is None
        else build_investigation_graph(supervisor_model, source_root)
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
