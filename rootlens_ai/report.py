"""Deterministic incident report assembly."""

from typing import NotRequired, TypedDict

from rootlens_ai.correlation import EvidenceCorrelation
from rootlens_ai.evidence import EvidenceRecord
from rootlens_ai.hypothesis_agent import HypothesisRecord
from rootlens_ai.hypothesis_verifier import HypothesisVerification
from rootlens_ai.intake import IncidentContext
from rootlens_ai.supervisor import SourceRequest


_EMPTY_INCIDENT_CONTEXT: IncidentContext = {
    "summary": None,
    "functionality_failed": None,
    "expected_behavior": None,
    "actual_behavior": None,
    "environment": None,
    "time_window_start": None,
    "time_window_end": None,
    "reproduction_steps": None,
}


class VerifiedFinding(TypedDict):
    hypothesis_id: str
    rank: int
    statement: str
    evidence_ids: list[str]
    verification_reason: str


class UnverifiedHypothesis(TypedDict):
    hypothesis_id: str
    statement: str
    evidence_ids: list[str]
    verification_status: str
    reason: str


class ConfidenceScore(TypedDict):
    score: int
    level: str
    reinvestigate_recommended: bool
    recommended_sources: list[str]
    rationale: str


class PipelineStep(TypedDict):
    step: int
    name: str
    status: str
    summary: str


class InvestigationReport(TypedDict):
    status: str
    incident_context: IncidentContext
    intake_questions: list[str]
    next_action: str | None
    decision_reason: str | None
    observed_facts: list[EvidenceRecord]
    correlations: list[EvidenceCorrelation]
    hypotheses: list[HypothesisRecord]
    verified_findings: list[VerifiedFinding]
    unverified_hypotheses: list[UnverifiedHypothesis]
    evidence_gaps: list[str]
    source_request: SourceRequest | None
    confidence: ConfidenceScore
    pipeline_steps: list[PipelineStep]
    verification_note: str
    ranking_note: str


class ReportState(TypedDict):
    incident_context: NotRequired[IncidentContext]
    intake_questions: NotRequired[list[str]]
    evidence: NotRequired[list[EvidenceRecord]]
    correlations: NotRequired[list[EvidenceCorrelation]]
    hypotheses: NotRequired[list[HypothesisRecord]]
    verifications: NotRequired[list[HypothesisVerification]]
    source_request: NotRequired[SourceRequest]
    supervisor_decision: NotRequired[dict[str, object]]
    status: NotRequired[str]


def build_investigation_report(state: ReportState) -> InvestigationReport:
    """Separate observed evidence from hypotheses and verified assessments."""
    evidence = state.get("evidence", [])
    correlations = state.get("correlations", [])
    hypotheses = state.get("hypotheses", [])
    verifications = {
        item["hypothesis_id"]: item
        for item in state.get("verifications", [])
    }
    decision = state.get("supervisor_decision", {})
    next_action = decision.get("next_action")
    decision_reason = decision.get("reason")
    if next_action is not None and not isinstance(next_action, str):
        raise ValueError("Supervisor next_action must be a string.")
    if decision_reason is not None and not isinstance(decision_reason, str):
        raise ValueError("Supervisor reason must be a string.")

    verified_findings: list[VerifiedFinding] = []
    unverified_hypotheses: list[UnverifiedHypothesis] = []
    evidence_gaps: list[str] = []
    for rank, hypothesis in enumerate(hypotheses, start=1):
        verification = verifications.get(hypothesis["hypothesis_id"])
        if verification is not None and verification["status"] == "supported":
            verified_findings.append(
                {
                    "hypothesis_id": hypothesis["hypothesis_id"],
                    "rank": rank,
                    "statement": hypothesis["statement"],
                    "evidence_ids": verification["evidence_ids"],
                    "verification_reason": verification["reason"],
                }
            )
            continue

        status = verification["status"] if verification else "not_verified"
        reason = (
            verification["reason"]
            if verification
            else "No verification result was produced."
        )
        unverified_hypotheses.append(
            {
                "hypothesis_id": hypothesis["hypothesis_id"],
                "statement": hypothesis["statement"],
                "evidence_ids": hypothesis["evidence_ids"],
                "verification_status": status,
                "reason": reason,
            }
        )
        evidence_gaps.append(reason)

    source_request = state.get("source_request")
    intake_questions = state.get("intake_questions", [])
    if source_request is not None:
        evidence_gaps.append(
            f"Additional {source_request['source']} evidence was requested: "
            f"{source_request['reason']}"
        )
    elif state.get("status") == "needs_input" and decision_reason:
        evidence_gaps.append(decision_reason)
    elif state.get("status") == "round_limit_reached" and decision_reason:
        evidence_gaps.append(decision_reason)
    if not evidence:
        evidence_gaps.append("No observations were collected.")
    if state.get("status") == "verification_complete" and not hypotheses:
        evidence_gaps.append("No evidence-cited hypothesis could be generated.")

    if source_request is not None:
        status = "source_requested"
    elif intake_questions or state.get("status") == "needs_input":
        status = "needs_input"
    elif state.get("status") == "round_limit_reached":
        status = "round_limit_reached"
    elif verified_findings:
        status = "findings_available"
    elif hypotheses or state.get("status") == "verification_complete":
        status = "insufficient_evidence"
    elif state.get("status") == "stopped":
        status = "stopped"
    else:
        status = "evidence_only"

    confidence = _compute_confidence(
        evidence=evidence,
        correlations=correlations,
        verified_findings=verified_findings,
        evidence_gaps=evidence_gaps,
        source_request=source_request,
        intake_questions=intake_questions,
    )
    pipeline_steps = _build_pipeline_steps(
        incident_context=state.get("incident_context", _EMPTY_INCIDENT_CONTEXT),
        intake_questions=intake_questions,
        evidence=evidence,
        correlations=correlations,
        next_action=next_action,
        decision_reason=decision_reason,
        source_request=source_request,
        hypotheses=hypotheses,
    )

    return {
        "status": status,
        "incident_context": state.get("incident_context", _EMPTY_INCIDENT_CONTEXT),
        "intake_questions": intake_questions,
        "next_action": next_action,
        "decision_reason": decision_reason,
        "observed_facts": evidence,
        "correlations": correlations,
        "hypotheses": hypotheses,
        "verified_findings": verified_findings,
        "unverified_hypotheses": unverified_hypotheses,
        "evidence_gaps": evidence_gaps,
        "source_request": source_request,
        "confidence": confidence,
        "pipeline_steps": pipeline_steps,
        "verification_note": (
            "Supported means assessed against supplied evidence with valid "
            "references; it is not proof of causation."
        ),
        "ranking_note": (
            "Rank follows the hypothesis generator's order and is not a "
            "calibrated confidence score."
        ),
    }


def _compute_confidence(
    *,
    evidence: list[EvidenceRecord],
    correlations: list[EvidenceCorrelation],
    verified_findings: list[VerifiedFinding],
    evidence_gaps: list[str],
    source_request: SourceRequest | None,
    intake_questions: list[str],
) -> ConfidenceScore:
    has_code_match = any(
        item.get("source_type") == "code" or item.get("source") == "code"
        for item in evidence
    )
    has_stack_trace = any(
        item.get("source_type") == "stack_trace"
        or "stack" in str(item.get("source_reference", "")).lower()
        for item in evidence
    )

    score = 20 if evidence else 0
    score += min(25, len(correlations) * 15)
    if has_code_match:
        score += 20
    score += min(30, len(verified_findings) * 20)
    score -= min(35, len(evidence_gaps) * 10)
    if source_request is not None:
        score -= 15
    if intake_questions:
        score -= 10
    score = max(0, min(100, score))

    if score >= 70:
        level = "high"
    elif score >= 40:
        level = "medium"
    else:
        level = "low"

    reinvestigate_recommended = (
        score < 70
        or bool(evidence_gaps)
        or source_request is not None
        or not verified_findings
    )

    recommended_sources: list[str] = []
    if source_request is not None:
        recommended_sources.append(str(source_request["source"]))
    if not has_code_match:
        recommended_sources.append("source_code")
    if not has_stack_trace:
        recommended_sources.append("stack_trace")
    if evidence_gaps or not verified_findings:
        recommended_sources.extend(["database_info", "api_network_logs"])
    recommended_sources = list(dict.fromkeys(recommended_sources))

    rationale = (
        f"Score {score}/100 ({level}): {len(evidence)} observed facts, "
        f"{len(correlations)} correlations, "
        f"{'code context matched' if has_code_match else 'no code context'}, "
        f"{len(evidence_gaps)} evidence gaps."
    )
    return {
        "score": score,
        "level": level,
        "reinvestigate_recommended": reinvestigate_recommended,
        "recommended_sources": recommended_sources,
        "rationale": rationale,
    }


def _build_pipeline_steps(
    *,
    incident_context: IncidentContext,
    intake_questions: list[str],
    evidence: list[EvidenceRecord],
    correlations: list[EvidenceCorrelation],
    next_action: str | None,
    decision_reason: str | None,
    source_request: SourceRequest | None,
    hypotheses: list[HypothesisRecord],
) -> list[PipelineStep]:
    has_log = any(
        item.get("source_type") == "log"
        or "log" in str(item.get("source_reference", "")).lower()
        for item in evidence
    )
    has_stack = any(
        item.get("source_type") == "stack_trace"
        or "stack" in str(item.get("source_reference", "")).lower()
        for item in evidence
    )
    has_supervisor = bool(next_action or decision_reason or source_request)

    return [
        {
            "step": 1,
            "name": "Incident Intake",
            "status": "completed",
            "summary": (
                f"{len(intake_questions)} follow-up question(s)"
                if intake_questions
                else "Incident context captured"
            ),
        },
        {
            "step": 2,
            "name": "Log Analyzer",
            "status": "completed" if has_log else "skipped",
            "summary": "Application log analyzed" if has_log else "No log observations",
        },
        {
            "step": 3,
            "name": "Stack Trace Analyzer",
            "status": "completed" if has_stack else "skipped",
            "summary": (
                "Stack trace frames extracted"
                if has_stack
                else "No stack trace provided"
            ),
        },
        {
            "step": 4,
            "name": "Evidence Builder",
            "status": "completed" if evidence else "skipped",
            "summary": f"{len(evidence)} normalized evidence record(s)",
        },
        {
            "step": 5,
            "name": "Evidence Correlation",
            "status": "completed" if (correlations or evidence) else "skipped",
            "summary": f"{len(correlations)} correlation(s) found",
        },
        {
            "step": 6,
            "name": "Investigation Supervisor",
            "status": "completed" if has_supervisor else "skipped",
            "summary": decision_reason or next_action or "Supervisor review complete",
        },
        {
            "step": 7,
            "name": "Hypothesis Agent",
            "status": "completed" if hypotheses else "skipped",
            "summary": f"{len(hypotheses)} root-cause hypothesis(es) generated",
        },
    ]
