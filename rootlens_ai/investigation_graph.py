"""Combine the log and stack-trace agents in one LangGraph workflow."""

from pathlib import Path
from typing import NotRequired, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from rootlens_ai.code_context import CodeContextItem, analyze_code_context
from rootlens_ai.correlation import EvidenceCorrelation, correlate_evidence
from rootlens_ai.evidence import EvidenceRecord, build_evidence, validate_evidence
from rootlens_ai.evidence_sources import (
    ExternalSourceName,
    EvidenceSourceRegistry,
    SourceCollectionRequest,
)
from rootlens_ai.hypothesis_agent import (
    HypothesisRecord,
    build_hypothesis_node,
)
from rootlens_ai.hypothesis_verifier import (
    HypothesisVerification,
    build_verification_node,
)
from rootlens_ai.intake import IncidentContext, IntakeState, build_intake_node
from rootlens_ai.log_analyzer import analyze_log_text
from rootlens_ai.report import (
    InvestigationReport,
    ReportState,
    build_investigation_report,
)
from rootlens_ai.stack_trace_analyzer import StackTraceState, analyze_stack_trace
from rootlens_ai.supervisor import (
    SOURCE_NAMES,
    SourceName,
    SourceRequest,
    build_supervisor_node,
)


class InvestigationState(TypedDict):
    incident_description: NotRequired[str | None]
    incident_context: NotRequired[IncidentContext]
    intake_questions: NotRequired[list[str]]
    log_text: NotRequired[str | None]
    log_source_reference: NotRequired[str | None]
    stack_trace_text: NotRequired[str | None]
    stack_trace_source_reference: NotRequired[str | None]
    log_analysis: NotRequired[dict[str, list[str]] | None]
    stack_trace_analysis: NotRequired[StackTraceState | None]
    evidence: NotRequired[list[EvidenceRecord]]
    correlations: NotRequired[list[EvidenceCorrelation]]
    code_context: NotRequired[list[CodeContextItem]]
    hypotheses: NotRequired[list[HypothesisRecord]]
    verifications: NotRequired[list[HypothesisVerification]]
    report: NotRequired[InvestigationReport]
    available_sources: NotRequired[list[SourceName]]
    used_sources: NotRequired[list[SourceName]]
    attempted_sources: NotRequired[list[SourceName]]
    allowed_tools: NotRequired[list[str]]
    investigation_round: NotRequired[int]
    max_investigation_rounds: NotRequired[int]
    correlation_window_seconds: NotRequired[int]
    supervisor_decision: NotRequired[dict[str, object]]
    source_request: NotRequired[SourceRequest]
    status: NotRequired[str]


def _build_intake_node(model: BaseChatModel | None):
    intake = build_intake_node(model)

    def run(state: InvestigationState) -> dict[str, object]:
        return intake(
            {
                "incident_description": state.get("incident_description"),
                "incident_context": state.get("incident_context", {}),
            }
        )

    return run


def _route_after_correlation(state: InvestigationState) -> str:
    return "report" if state.get("intake_questions") else "supervisor"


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


def _correlate_evidence(
    state: InvestigationState,
) -> dict[str, list[EvidenceCorrelation]]:
    context = state.get("incident_context", {})
    return {
        "correlations": correlate_evidence(
            state.get("evidence", []),
            time_window_seconds=state.get("correlation_window_seconds", 60),
            incident_start=context.get("time_window_start"),
            incident_end=context.get("time_window_end"),
        )
    }


def _route_supervisor(
    state: InvestigationState,
    source_root: str | Path | None,
    evidence_sources: EvidenceSourceRegistry | None,
) -> str:
    action = state["supervisor_decision"]["next_action"]
    if action == "code" and source_root is not None:
        return "code_context"
    if action == "hypothesis":
        return "hypothesis_generation"
    if (
        action in {"database", "network"}
        and evidence_sources is not None
        and action in evidence_sources.source_names
    ):
        return "collect_external_evidence"
    return "source_request" if action in SOURCE_NAMES else "finish"


def _build_supervisor_node(
    model: BaseChatModel,
    max_investigation_rounds: int,
):
    decide = build_supervisor_node(model)

    def run(state: InvestigationState) -> dict[str, object]:
        investigation_round = state.get("investigation_round", 0)
        if investigation_round >= max_investigation_rounds:
            return {
                "supervisor_decision": {
                    "next_action": "stop",
                    "reason": (
                        "The maximum investigation rounds were reached; "
                        "stopping to keep this investigation bounded."
                    ),
                    "evidence_ids": [],
                },
                "status": "round_limit_reached",
            }

        attempted_sources = list(state.get("attempted_sources", []))
        attempted = set(attempted_sources)
        available_sources = [
            source
            for source in state.get("available_sources", [])
            if source not in attempted
        ]
        result = decide(
            {
                "evidence": state.get("evidence", []),
                "available_sources": available_sources,
                "correlations": state.get("correlations", []),
                "incident_context": state.get("incident_context", {}),
            }
        )
        decision = result["supervisor_decision"]
        next_action = decision["next_action"]
        if next_action in SOURCE_NAMES and next_action not in attempted:
            attempted_sources.append(next_action)
        return {
            **result,
            "attempted_sources": attempted_sources,
            "investigation_round": investigation_round + 1,
        }

    return run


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


def _collect_external_evidence(
    state: InvestigationState,
    evidence_sources: EvidenceSourceRegistry,
) -> dict[str, object]:
    decision = state["supervisor_decision"]
    action = decision["next_action"]
    if action == "database":
        source_name: ExternalSourceName = "database"
    elif action == "network":
        source_name = "network"
    else:
        raise ValueError("Only database or network collectors can run here.")
    reason = decision["reason"]
    evidence_ids = decision["evidence_ids"]
    if not isinstance(reason, str) or not isinstance(evidence_ids, list):
        raise ValueError("Supervisor source decision is malformed.")
    if any(not isinstance(evidence_id, str) for evidence_id in evidence_ids):
        raise ValueError("Supervisor source decision contains invalid evidence IDs.")
    valid_evidence_ids = [
        evidence_id
        for evidence_id in evidence_ids
        if isinstance(evidence_id, str)
    ]

    existing_evidence = state.get("evidence", [])
    request: SourceCollectionRequest = {
        "source": source_name,
        "reason": reason,
        "evidence_ids": valid_evidence_ids,
        "incident_context": state.get("incident_context", {}),
        "evidence": existing_evidence,
        "max_results": 25,
    }
    new_evidence = evidence_sources.collect(request, existing_evidence)
    evidence = [*existing_evidence, *new_evidence]
    validate_evidence(evidence)
    used_sources = list(state.get("used_sources", []))
    if source_name not in used_sources:
        used_sources.append(source_name)
    return {
        "evidence": evidence,
        "used_sources": used_sources,
        "status": "source_collected" if new_evidence else "source_collected_empty",
    }


def _finish_supervision(state: InvestigationState) -> dict[str, str]:
    action = state["supervisor_decision"]["next_action"]
    if action == "stop" and state.get("status") == "round_limit_reached":
        return {"status": "round_limit_reached"}
    statuses = {
        "hypothesis": "ready_for_hypothesis",
        "request_input": "needs_input",
        "stop": "stopped",
    }
    return {"status": statuses[action]}


def _build_hypothesis_node(model: BaseChatModel):
    generate = build_hypothesis_node(model)

    def run(state: InvestigationState) -> dict[str, object]:
        return {
            **generate(
                {
                    "evidence": state.get("evidence", []),
                    "correlations": state.get("correlations", []),
                }
            ),
            "status": "hypotheses_generated",
        }

    return run


def _build_verification_node(model: BaseChatModel):
    verify = build_verification_node(model)

    def run(state: InvestigationState) -> dict[str, object]:
        return {
            **verify(
                {
                    "evidence": state.get("evidence", []),
                    "hypotheses": state.get("hypotheses", []),
                }
            ),
            "status": "verification_complete",
        }

    return run


def _build_report_node(state: ReportState) -> dict[str, object]:
    report = build_investigation_report(state)
    return {"report": report, "status": report["status"]}


def _run_code_context(
    state: InvestigationState,
    source_root: str | Path,
) -> dict[str, object]:
    trace = state.get("stack_trace_analysis")
    frames = trace["frames"] if trace else []
    code_context = analyze_code_context(frames, source_root)
    return {"code_context": code_context}


def _append_code_evidence(
    state: InvestigationState,
) -> dict[str, object]:
    code_context = state.get("code_context", [])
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
    used_sources = list(state.get("used_sources", []))
    if "code" not in used_sources:
        used_sources.append("code")
    status = (
        "code_context_ready"
        if any(item["status"] == "resolved" for item in code_context)
        else "code_context_unresolved"
    )
    return {
        "evidence": evidence,
        "used_sources": used_sources,
        "status": status,
    }


def build_investigation_graph(
    supervisor_model: BaseChatModel | None = None,
    source_root: str | Path | None = None,
    hypothesis_model: BaseChatModel | None = None,
    verifier_model: BaseChatModel | None = None,
    intake_model: BaseChatModel | None = None,
    max_investigation_rounds: int = 3,
    evidence_sources: EvidenceSourceRegistry | None = None,
):
    if not 1 <= max_investigation_rounds <= 5:
        raise ValueError("max_investigation_rounds must be between 1 and 5.")

    builder = StateGraph(InvestigationState)
    builder.add_node(
        "intake",
        _build_intake_node(intake_model or supervisor_model),
    )
    builder.add_node("log_analyzer", _run_log_analyzer)
    builder.add_node("stack_trace_analyzer", _run_stack_trace_analyzer)
    builder.add_node("build_evidence", _build_evidence)
    builder.add_node("correlate_evidence", _correlate_evidence)
    builder.add_node("report", _build_report_node)
    builder.add_edge(START, "intake")
    builder.add_edge("intake", "log_analyzer")
    builder.add_edge("intake", "stack_trace_analyzer")
    builder.add_edge(["log_analyzer", "stack_trace_analyzer"], "build_evidence")

    if supervisor_model is None:
        builder.add_edge("build_evidence", "correlate_evidence")
        builder.add_edge("correlate_evidence", "report")
        builder.add_edge("report", END)
    else:
        builder.add_node(
            "supervisor",
            _build_supervisor_node(supervisor_model, max_investigation_rounds),
        )
        builder.add_node(
            "hypothesis_generation",
            _build_hypothesis_node(hypothesis_model or supervisor_model),
        )
        builder.add_node(
            "hypothesis_verification",
            _build_verification_node(verifier_model or supervisor_model),
        )
        builder.add_node("source_request", _make_source_request)
        builder.add_node("finish", _finish_supervision)
        if evidence_sources is not None:
            builder.add_node(
                "collect_external_evidence",
                lambda state: _collect_external_evidence(state, evidence_sources),
            )
        if source_root is not None:
            builder.add_node(
                "code_context",
                lambda state: _run_code_context(state, source_root),
            )
            builder.add_node("append_code_evidence", _append_code_evidence)
        builder.add_edge("build_evidence", "correlate_evidence")
        builder.add_conditional_edges(
            "correlate_evidence",
            _route_after_correlation,
            {"report": "report", "supervisor": "supervisor"},
        )
        route_map = {
            "source_request": "source_request",
            "finish": "finish",
            "hypothesis_generation": "hypothesis_generation",
        }
        if source_root is not None:
            route_map["code_context"] = "code_context"
        if evidence_sources is not None:
            route_map["collect_external_evidence"] = "collect_external_evidence"
        builder.add_conditional_edges(
            "supervisor",
            lambda state: _route_supervisor(state, source_root, evidence_sources),
            route_map,
        )
        builder.add_edge("source_request", "report")
        builder.add_edge("finish", "report")
        builder.add_edge("hypothesis_generation", "hypothesis_verification")
        builder.add_edge("hypothesis_verification", "report")
        builder.add_edge("report", END)
        if source_root is not None:
            builder.add_edge("code_context", "append_code_evidence")
            builder.add_edge("append_code_evidence", "correlate_evidence")
        if evidence_sources is not None:
            builder.add_edge("collect_external_evidence", "correlate_evidence")

    return builder.compile()


investigation_graph = build_investigation_graph()


def get_investigation_graph_mermaid(
    supervisor_model: BaseChatModel,
    source_root: str | Path | None = None,
    hypothesis_model: BaseChatModel | None = None,
    verifier_model: BaseChatModel | None = None,
    intake_model: BaseChatModel | None = None,
    max_investigation_rounds: int = 3,
    evidence_sources: EvidenceSourceRegistry | None = None,
) -> str:
    """Return Mermaid source for the configured LangGraph without running it."""
    graph = build_investigation_graph(
        supervisor_model,
        source_root,
        hypothesis_model,
        verifier_model,
        intake_model,
        max_investigation_rounds,
        evidence_sources,
    )
    return graph.get_graph().draw_mermaid()


def analyze_incident(
    log_text: str | None = None,
    stack_trace_text: str | None = None,
    log_source_reference: str | None = None,
    stack_trace_source_reference: str | None = None,
    available_sources: list[SourceName] | None = None,
    supervisor_model: BaseChatModel | None = None,
    source_root: str | Path | None = None,
    hypothesis_model: BaseChatModel | None = None,
    verifier_model: BaseChatModel | None = None,
    intake_model: BaseChatModel | None = None,
    correlation_window_seconds: int = 60,
    incident_description: str | None = None,
    incident_context: IncidentContext | None = None,
    max_investigation_rounds: int = 3,
    evidence_sources: EvidenceSourceRegistry | None = None,
) -> InvestigationState:
    """Run analyzers and, when configured, route the next investigation step."""
    if "code" in (available_sources or []) and source_root is None:
        raise ValueError("A source_root is required to enable the code source.")
    if not 0 <= correlation_window_seconds <= 300:
        raise ValueError("correlation_window_seconds must be between 0 and 300.")
    if not 1 <= max_investigation_rounds <= 5:
        raise ValueError("max_investigation_rounds must be between 1 and 5.")
    graph = (
        investigation_graph
        if supervisor_model is None and intake_model is None
        else build_investigation_graph(
            supervisor_model,
            source_root,
            hypothesis_model,
            verifier_model,
            intake_model,
            max_investigation_rounds,
            evidence_sources,
        )
    )
    return graph.invoke(
        {
            "incident_description": incident_description,
            "incident_context": incident_context or {},
            "log_text": log_text,
            "log_source_reference": log_source_reference,
            "stack_trace_text": stack_trace_text,
            "stack_trace_source_reference": stack_trace_source_reference,
            "available_sources": available_sources or [],
            "used_sources": [],
            "attempted_sources": [],
            "allowed_tools": [
                source_name
                for source_name in evidence_sources.source_names
                if source_name in (available_sources or [])
            ]
            if evidence_sources is not None
            else [],
            "investigation_round": 0,
            "max_investigation_rounds": max_investigation_rounds,
            "correlation_window_seconds": correlation_window_seconds,
        }
    )
