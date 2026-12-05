from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CanonicalEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    event_id: str
    timestamp: datetime
    service_name: str
    severity: str = "INFO"
    message: str
    event_template: str | None = None
    trace_id: str | None = None
    span_id: str | None = None
    parent_span_id: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    source: str = "unknown"
