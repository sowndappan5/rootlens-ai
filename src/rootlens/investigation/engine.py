from __future__ import annotations

from time import perf_counter

from rootlens.anomaly_detection.detector import StatisticalAnomalyDetector
from rootlens.correlation.temporal import correlate
from rootlens.dependency_graph.graph import DependencyGraph
from rootlens.ingestion.parser import ingest_text
from rootlens.log_analysis.aggregation import aggregate_events
from rootlens.ranking.ranker import Ranker
from rootlens.schemas.results import InvestigationReport


class InvestigationEngine:
    def __init__(
        self,
        graph: DependencyGraph | None = None,
        detector: StatisticalAnomalyDetector | None = None,
        ranker: Ranker | None = None,
    ) -> None:
        self.graph = graph or DependencyGraph()
        self.detector = detector or StatisticalAnomalyDetector()
        self.ranker = ranker or Ranker()

    def investigate(
        self,
        telemetry_text: str,
        window_seconds: int = 300,
    ) -> InvestigationReport:
        started = perf_counter()
        events, issues = ingest_text(telemetry_text)
        events.sort(key=lambda event: event.timestamp)
        groups = aggregate_events(events)
        anomalies = self.detector.detect(events, groups)
        temporal = correlate(
            [group for group in groups if (group["service_name"], group["event_template"]) in
             {anomaly.group_key for anomaly in anomalies}],
            window_seconds,
        )
        affected_services = sorted({event.service_name for event in events if event.severity in {"ERROR", "CRITICAL", "WARNING"}})
        candidates = self.ranker.rank(anomalies, groups, temporal, self.graph, affected_services)

        recognized_cause = (
            candidates
            and candidates[0].score >= 0.35
            and not candidates[0].root_cause.startswith("Unclassified abnormal pattern")
        )
        status = "localized" if recognized_cause else "inconclusive"
        relevant_event_count = sum(len(candidate.evidence[0].event_ids) for candidate in candidates)
        timeline = [
            {
                "timestamp": event.timestamp.isoformat(),
                "service": event.service_name,
                "severity": event.severity,
                "message": event.message,
                "event_id": event.event_id,
            }
            for event in events
            if event.severity in {"WARNING", "ERROR", "CRITICAL"}
        ]
        limitations = [
            "Temporal precedence and correlation do not establish causation.",
            "Candidate scores are transparent heuristics, not calibrated probabilities.",
        ]
        if not candidates:
            limitations.append("No sufficient abnormal error-frequency evidence was found.")
        if issues:
            limitations.append(f"{len(issues)} telemetry record(s) were invalid or missing and excluded.")
        if status == "inconclusive":
            summary = "Investigation inconclusive: insufficient or ambiguous evidence."
        elif candidates:
            summary = f"Probable root cause: {candidates[0].root_cause} in {candidates[0].service_name}."
        else:
            summary = "No incident evidence found."

        return InvestigationReport(
            status=status,
            incident_summary=summary,
            processed_event_count=len(events),
            relevant_event_count=relevant_event_count,
            affected_services=affected_services,
            ranked_candidates=candidates,
            evidence_timeline=timeline,
            dependency_relationships=self.graph.relationships(),
            suggested_steps=[
                "Review the first abnormal event and linked trace identifiers.",
                "Check deployment changes and configuration in the ranked service.",
                "Verify dependency health before drawing a causal conclusion.",
            ],
            limitations=limitations,
            validation_issues=issues,
            execution_duration_ms=round((perf_counter() - started) * 1000, 3),
        )
