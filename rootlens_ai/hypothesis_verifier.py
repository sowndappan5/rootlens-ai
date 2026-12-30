"""Assess hypotheses against supplied evidence with a LangChain chat model."""

import json
from typing import Literal, NotRequired, TypedDict

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field

from rootlens_ai.evidence import EvidenceRecord
from rootlens_ai.hypothesis_agent import HypothesisRecord


class VerificationDraft(BaseModel):
    hypothesis_id: str
    status: Literal["supported", "contradicted", "insufficient"]
    reason: str = Field(description="Evidence-based assessment with uncertainty.")
    evidence_ids: list[str] = Field(
        description="Supplied evidence IDs relevant to this assessment."
    )


class VerificationSet(BaseModel):
    results: list[VerificationDraft]


class HypothesisVerification(TypedDict):
    hypothesis_id: str
    statement: str
    status: Literal["supported", "contradicted", "insufficient"]
    reason: str
    evidence_ids: list[str]


class VerificationState(TypedDict):
    evidence: NotRequired[list[EvidenceRecord]]
    hypotheses: NotRequired[list[HypothesisRecord]]


def build_verification_node(model: BaseChatModel):
    structured_model = model.with_structured_output(VerificationSet)

    def verify(
        state: VerificationState,
    ) -> dict[str, list[HypothesisVerification]]:
        evidence = state.get("evidence", [])
        hypotheses = state.get("hypotheses", [])
        if not hypotheses:
            return {"verifications": []}

        prompt = (
            "Assess each hypothesis only against the supplied observations. "
            "Return exactly one result per hypothesis. Use supported only when "
            "the cited observations support the claim, contradicted when they "
            "conflict, and insufficient when they do neither. Do not treat "
            "correlation or temporal proximity as proof of causation. Cite "
            "only supplied evidence IDs and state uncertainty plainly.\n"
            f"hypotheses={json.dumps(hypotheses)}\n"
            f"evidence={json.dumps(evidence)}"
        )
        response = structured_model.invoke(prompt)
        verification_set = (
            response
            if isinstance(response, VerificationSet)
            else VerificationSet.model_validate(response)
        )

        hypothesis_by_id = {
            item["hypothesis_id"]: item for item in hypotheses
        }
        known_evidence_ids = {item["evidence_id"] for item in evidence}
        results_by_id: dict[str, VerificationDraft] = {}
        for result in verification_set.results:
            if result.hypothesis_id not in hypothesis_by_id:
                raise ValueError(
                    f"Verifier referenced unknown hypothesis "
                    f"'{result.hypothesis_id}'."
                )
            if result.hypothesis_id in results_by_id:
                raise ValueError(
                    f"Verifier returned duplicate result for "
                    f"'{result.hypothesis_id}'."
                )
            if not result.reason.strip():
                raise ValueError("Verification results must include a reason.")
            unknown_ids = set(result.evidence_ids) - known_evidence_ids
            if unknown_ids:
                names = ", ".join(sorted(unknown_ids))
                raise ValueError(
                    f"Verifier cited unknown evidence ID(s): {names}."
                )
            if result.status != "insufficient" and not result.evidence_ids:
                raise ValueError(
                    "Supported or contradicted results must cite evidence IDs."
                )
            results_by_id[result.hypothesis_id] = result

        missing_ids = set(hypothesis_by_id) - set(results_by_id)
        if missing_ids:
            names = ", ".join(sorted(missing_ids))
            raise ValueError(f"Verifier omitted hypothesis result(s): {names}.")

        verifications = []
        for hypothesis in hypotheses:
            result = results_by_id[hypothesis["hypothesis_id"]]
            verifications.append(
                {
                    "hypothesis_id": hypothesis["hypothesis_id"],
                    "statement": hypothesis["statement"],
                    "status": result.status,
                    "reason": result.reason,
                    "evidence_ids": result.evidence_ids,
                }
            )
        return {"verifications": verifications}

    return verify
