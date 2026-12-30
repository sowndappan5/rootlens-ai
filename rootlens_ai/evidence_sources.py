"""Registry for explicitly configured, read-only evidence collectors."""

from typing import Literal, Protocol, TypedDict

from rootlens_ai.evidence import EvidenceRecord, validate_evidence
from rootlens_ai.intake import IncidentContext


ExternalSourceName = Literal["database", "network"]
MAX_SOURCE_RECORDS = 25


class SourceCollectionRequest(TypedDict):
    source: ExternalSourceName
    reason: str
    evidence_ids: list[str]
    incident_context: IncidentContext
    evidence: list[EvidenceRecord]
    max_results: int


class ReadOnlyEvidenceSource(Protocol):
    """Implement a collector that only reads its configured source."""

    source_name: ExternalSourceName

    def collect(self, request: SourceCollectionRequest) -> list[EvidenceRecord]:
        """Return source-linked observations without modifying the source."""
        ...


class EvidenceSourceRegistry:
    """Hold explicitly registered external collectors and validate their output."""

    def __init__(self, sources: list[ReadOnlyEvidenceSource] | None = None):
        self._sources: dict[ExternalSourceName, ReadOnlyEvidenceSource] = {}
        for source in sources or []:
            self.register(source)

    @property
    def source_names(self) -> list[ExternalSourceName]:
        return sorted(self._sources)

    def register(self, source: ReadOnlyEvidenceSource) -> None:
        if source.source_name not in {"database", "network"}:
            raise ValueError(
                f"Unsupported external evidence source '{source.source_name}'."
            )
        if source.source_name in self._sources:
            raise ValueError(
                f"Evidence source '{source.source_name}' is already registered."
            )
        self._sources[source.source_name] = source

    def collect(
        self,
        request: SourceCollectionRequest,
        existing_evidence: list[EvidenceRecord],
    ) -> list[EvidenceRecord]:
        source_name = request["source"]
        source = self._sources.get(source_name)
        if source is None:
            raise ValueError(
                f"No evidence collector is registered for '{source_name}'."
            )
        if not 1 <= request["max_results"] <= MAX_SOURCE_RECORDS:
            raise ValueError(
                f"Collector result limit must be between 1 and {MAX_SOURCE_RECORDS}."
            )

        records = source.collect(request)
        if not isinstance(records, list):
            raise ValueError("Evidence collectors must return a list of records.")
        if len(records) > request["max_results"]:
            raise ValueError(
                f"Evidence collector '{source_name}' exceeded its result limit."
            )
        validate_evidence(records)

        existing_ids = {record["evidence_id"] for record in existing_evidence}
        for record in records:
            if record["source_type"] != source_name:
                raise ValueError(
                    f"Collector '{source_name}' returned evidence tagged as "
                    f"'{record['source_type']}'."
                )
            if record["evidence_id"] in existing_ids:
                raise ValueError(
                    f"Evidence collector returned duplicate ID "
                    f"'{record['evidence_id']}'."
                )
            existing_ids.add(record["evidence_id"])

        return records
