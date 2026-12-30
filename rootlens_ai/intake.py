"""Normalize incident context and identify missing developer-provided details."""

import json
from datetime import datetime
from typing import NotRequired, TypedDict

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel


class IncidentContext(TypedDict):
    summary: str | None
    functionality_failed: str | None
    expected_behavior: str | None
    actual_behavior: str | None
    environment: str | None
    time_window_start: str | None
    time_window_end: str | None
    reproduction_steps: str | None


class IncidentContextDraft(BaseModel):
    summary: str | None = None
    functionality_failed: str | None = None
    expected_behavior: str | None = None
    actual_behavior: str | None = None
    environment: str | None = None
    time_window_start: str | None = None
    time_window_end: str | None = None
    reproduction_steps: str | None = None


class IntakeState(TypedDict):
    incident_description: NotRequired[str | None]
    incident_context: NotRequired[IncidentContext]


_CONTEXT_FIELDS = tuple(IncidentContextDraft.model_fields)
_REQUIRED_CONTEXT_FIELDS = {
    "functionality_failed": "What functionality or operation failed?",
    "expected_behavior": "What did you expect to happen?",
    "actual_behavior": "What happened instead?",
}


def _validate_time_window(context: IncidentContext) -> None:
    parsed: dict[str, datetime] = {}
    for field in ("time_window_start", "time_window_end"):
        value = context[field]
        if value is None:
            continue
        try:
            parsed[field] = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError(f"{field} must be an ISO-8601 datetime.") from error

    start = parsed.get("time_window_start")
    end = parsed.get("time_window_end")
    if start is not None and end is not None:
        try:
            if start > end:
                raise ValueError("time_window_start must not be after time_window_end.")
        except TypeError as error:
            raise ValueError(
                "Time-window endpoints must both include a timezone or both omit it."
            ) from error


def build_intake_node(model: BaseChatModel | None = None):
    """Create an intake node; use a model only to organize supplied description."""
    structured_model = (
        model.with_structured_output(IncidentContextDraft) if model else None
    )

    def intake(state: IntakeState) -> dict[str, object]:
        description = (state.get("incident_description") or "").strip()
        supplied_context = state.get("incident_context", {})
        normalized: dict[str, str | None] = {
            field: None for field in _CONTEXT_FIELDS
        }

        if structured_model is not None and description:
            supplied = {
                field: value
                for field, value in supplied_context.items()
                if value is not None
            }
            prompt = (
                "Organize only facts explicitly present in this incident "
                "description and supplied structured context. Do not infer "
                "causes or fill gaps. Use null for unknown values. Keep "
                "every extracted field value as an exact phrase copied from "
                "the supplied text. Keep reproduction steps and time window "
                "exactly as supplied.\n"
                f"description={json.dumps(description)}\n"
                f"structured_context={json.dumps(supplied)}"
            )
            response = structured_model.invoke(prompt)
            draft = (
                response
                if isinstance(response, IncidentContextDraft)
                else IncidentContextDraft.model_validate(response)
            )
            source_text = "\n".join(
                [description, *(str(value) for value in supplied.values())]
            ).casefold()
            for field, value in draft.model_dump().items():
                if (
                    value
                    and field != "summary"
                    and value.casefold() in source_text
                ):
                    normalized[field] = value
            normalized["summary"] = description
        elif description:
            normalized["summary"] = description

        for field in _CONTEXT_FIELDS:
            supplied_value = supplied_context.get(field)
            if supplied_value is not None:
                cleaned = supplied_value.strip()
                normalized[field] = cleaned or None

        if description and normalized["summary"] is None:
            normalized["summary"] = description

        context = IncidentContext(**normalized)
        _validate_time_window(context)
        questions = [
            question
            for field, question in _REQUIRED_CONTEXT_FIELDS.items()
            if not context[field]
        ]
        return {
            "incident_context": context,
            "intake_questions": questions,
        }

    return intake
