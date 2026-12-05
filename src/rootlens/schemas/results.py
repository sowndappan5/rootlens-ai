from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ValidationIssue(BaseModel):
    index: int | None = None
    code: str
    message: str


class FactorScores(BaseModel):
    anomaly_strength: float = 0.0
    temporal_precedence: float = 0.0
    dependency_proximity: float = 0.0
    severity: float = 0.0
    frequency: float = 0.0


class Evidence(BaseModel):
    event_ids: list[str] = Field(default_factory=list)
    event_template: str
    service_name: str
    first_seen: str
    count: int
    description: str


class Candidate(BaseModel):
    candidate_id: str
    service_name: str
    root_cause: str
    score: float
    factors: FactorScores
    evidence: list[Evidence]
    contradictory_evidence: list[str] = Field(default_factory=list)
    explanation: str


class InvestigationReport(BaseModel):
    status: Literal["localized", "inconclusive"]
    incident_summary: str
    processed_event_count: int
    relevant_event_count: int
    affected_services: list[str]
    ranked_candidates: list[Candidate]
    evidence_timeline: list[dict]
    dependency_relationships: list[dict]
    suggested_steps: list[str]
    limitations: list[str]
    validation_issues: list[ValidationIssue]
    execution_duration_ms: float
