"""Structured next-step decisions for the investigation graph."""

import json
from typing import Literal, NotRequired, TypedDict

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field

from rootlens_ai.correlation import EvidenceCorrelation
from rootlens_ai.evidence import EvidenceRecord
from rootlens_ai.intake import IncidentContext


SourceName = Literal["database", "network", "code"]
SupervisorAction = Literal[
    "database",
    "network",
    "code",
    "hypothesis",
    "request_input",
    "stop",
]

SOURCE_NAMES = frozenset({"database", "network", "code"})


class SupervisorDecision(BaseModel):
    next_action: SupervisorAction
    reason: str = Field(description="Why this is the best next step.")
    evidence_ids: list[str] = Field(
        description="Evidence IDs supporting this decision."
    )


class SourceRequest(TypedDict):
    source: SourceName
    reason: str
    evidence_ids: list[str]


class SupervisorState(TypedDict):
    evidence: NotRequired[list[EvidenceRecord]]
    available_sources: NotRequired[list[SourceName]]
    correlations: NotRequired[list[EvidenceCorrelation]]
    incident_context: NotRequired[IncidentContext]


def build_supervisor_node(model: BaseChatModel):
    structured_model = model.with_structured_output(SupervisorDecision)

    def decide(state: SupervisorState) -> dict[str, dict[str, object]]:
        evidence = state.get("evidence", [])
        available_sources = state.get("available_sources", [])
        correlations = state.get("correlations", [])
        incident_context = state.get("incident_context", {})
        unsupported_sources = set(available_sources) - SOURCE_NAMES
        if unsupported_sources:
            names = ", ".join(sorted(unsupported_sources))
            raise ValueError(f"Unsupported available source(s): {names}.")

        context = [
            {
                "evidence_id": item["evidence_id"],
                "source_type": item["source_type"],
                "source_reference": item["source_reference"],
                "location": item["location"],
                "content": item["content"],
            }
            for item in evidence
        ]
        prompt = (
            "Choose exactly one next action for this incident investigation. "
            "You may select a source only if it appears in available_sources. "
            "Choose hypothesis if enough evidence exists to attempt a "
            "hypothesis, request_input if important evidence is unavailable, "
            "or stop if no useful step remains. Do not claim a root cause. "
            "Only cite evidence IDs included in the supplied evidence.\n"
            f"available_sources={json.dumps(available_sources)}\n"
            f"incident_context={json.dumps(incident_context)}\n"
            "Correlations are identifier-based links, not proof of cause.\n"
            f"correlations={json.dumps(correlations)}\n"
            f"evidence={json.dumps(context)}"
        )
        response = structured_model.invoke(prompt)
        decision = (
            response
            if isinstance(response, SupervisorDecision)
            else SupervisorDecision.model_validate(response)
        )

        if not decision.reason.strip():
            raise ValueError("Supervisor decision must include a reason.")
        if decision.next_action in SOURCE_NAMES:
            if decision.next_action not in available_sources:
                raise ValueError(
                    f"Supervisor selected unavailable source "
                    f"'{decision.next_action}'."
                )
        if (
            decision.next_action in SOURCE_NAMES | {"hypothesis"}
            and not decision.evidence_ids
        ):
            raise ValueError("Supervisor decision must cite evidence IDs.")

        known_ids = {item["evidence_id"] for item in evidence}
        unknown_ids = set(decision.evidence_ids) - known_ids
        if unknown_ids:
            names = ", ".join(sorted(unknown_ids))
            raise ValueError(f"Supervisor cited unknown evidence ID(s): {names}.")

        return {"supervisor_decision": decision.model_dump()}

    return decide
