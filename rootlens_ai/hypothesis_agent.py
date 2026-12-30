"""Generate evidence-cited hypotheses with a LangChain chat model."""

import json
from typing import NotRequired, TypedDict

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field

from rootlens_ai.correlation import EvidenceCorrelation
from rootlens_ai.evidence import EvidenceRecord


class HypothesisDraft(BaseModel):
    statement: str = Field(description="A possible explanation, not a verified fact.")
    evidence_ids: list[str] = Field(
        description="Evidence IDs that support this possible explanation."
    )


class HypothesisSet(BaseModel):
    hypotheses: list[HypothesisDraft] = Field(max_length=3)


class HypothesisRecord(TypedDict):
    hypothesis_id: str
    statement: str
    evidence_ids: list[str]


class HypothesisState(TypedDict):
    evidence: NotRequired[list[EvidenceRecord]]
    correlations: NotRequired[list[EvidenceCorrelation]]


def build_hypothesis_node(model: BaseChatModel):
    structured_model = model.with_structured_output(HypothesisSet)

    def generate(state: HypothesisState) -> dict[str, list[HypothesisRecord]]:
        evidence = state.get("evidence", [])
        if not evidence:
            return {"hypotheses": []}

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
            "Propose at most three possible explanations from the supplied "
            "observations. Every hypothesis must cite one or more supplied "
            "evidence IDs. Do not present a hypothesis as verified fact. "
            "Correlations are links, not proof of cause. Return an empty list "
            "if no useful explanation is supported.\n"
            f"evidence={json.dumps(context)}\n"
            f"correlations={json.dumps(state.get('correlations', []))}"
        )
        response = structured_model.invoke(prompt)
        hypothesis_set = (
            response
            if isinstance(response, HypothesisSet)
            else HypothesisSet.model_validate(response)
        )
        known_ids = {item["evidence_id"] for item in evidence}
        hypotheses: list[HypothesisRecord] = []
        for draft in hypothesis_set.hypotheses:
            if not draft.statement.strip():
                raise ValueError("Hypotheses must include a statement.")
            if not draft.evidence_ids:
                raise ValueError("Each hypothesis must cite evidence IDs.")
            unknown_ids = set(draft.evidence_ids) - known_ids
            if unknown_ids:
                names = ", ".join(sorted(unknown_ids))
                raise ValueError(f"Hypothesis cited unknown evidence ID(s): {names}.")
            hypotheses.append(
                {
                    "hypothesis_id": f"hypothesis-{len(hypotheses) + 1:03d}",
                    "statement": draft.statement,
                    "evidence_ids": draft.evidence_ids,
                }
            )

        return {"hypotheses": hypotheses}

    return generate
