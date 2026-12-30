"""Deterministic incident report assembly."""

from typing import NotRequired, TypedDict

from rootlens_ai.correlation import EvidenceCorrelation
from rootlens_ai.evidence import EvidenceRecord
from rootlens_ai.hypothesis_agent import HypothesisRecord
from rootlens_ai.hypothesis_verifier import HypothesisVerification
from rootlens_ai.supervisor import SourceRequest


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


class InvestigationReport(TypedDict):
    status: str
    next_action: str | None
    decision_reason: str | None
    observed_facts: list[EvidenceRecord]
    correlations: list[EvidenceCorrelation]
    hypotheses: list[HypothesisRecord]
    verified_findings: list[VerifiedFinding]
    unverified_hypotheses: list[UnverifiedHypothesis]
    evidence_gaps: list[str]
    source_request: SourceRequest | None
    verification_note: str
    ranking_note: str


class ReportState(TypedDict):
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
    if source_request is not None:
        evidence_gaps.append(
            f"Additional {source_request['source']} evidence was requested: "
            f"{source_request['reason']}"
        )
    elif state.get("status") == "needs_input" and decision_reason:
        evidence_gaps.append(decision_reason)
    if not evidence:
        evidence_gaps.append("No observations were collected.")
    if state.get("status") == "verification_complete" and not hypotheses:
        evidence_gaps.append("No evidence-cited hypothesis could be generated.")

    if source_request is not None:
        status = "source_requested"
    elif state.get("status") == "needs_input":
        status = "needs_input"
    elif verified_findings:
        status = "findings_available"
    elif hypotheses or state.get("status") == "verification_complete":
        status = "insufficient_evidence"
    elif state.get("status") == "stopped":
        status = "stopped"
    else:
        status = "evidence_only"

    return {
        "status": status,
        "next_action": next_action,
        "decision_reason": decision_reason,
        "observed_facts": evidence,
        "correlations": correlations,
        "hypotheses": hypotheses,
        "verified_findings": verified_findings,
        "unverified_hypotheses": unverified_hypotheses,
        "evidence_gaps": evidence_gaps,
        "source_request": source_request,
        "verification_note": (
            "Supported means assessed against supplied evidence with valid "
            "references; it is not proof of causation."
        ),
        "ranking_note": (
            "Rank follows the hypothesis generator's order and is not a "
            "calibrated confidence score."
        ),
    }
