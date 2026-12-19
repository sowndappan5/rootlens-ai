from __future__ import annotations

import json
import statistics
import time
from collections.abc import Callable
from math import ceil
from pathlib import Path

from rootlens.anomaly_detection.detector import StatisticalAnomalyDetector
from rootlens.dataset.generator import SCENARIOS, SyntheticDatasetGenerator
from rootlens.dependency_graph.graph import DependencyGraph
from rootlens.ingestion.parser import ingest_text
from rootlens.investigation.engine import InvestigationEngine
from rootlens.log_analysis.aggregation import aggregate_events

DEV_SEEDS = (2026,)
HELD_OUT_SEEDS = (101, 211)
def _rate(numerator: int, denominator: int) -> dict[str, int | float]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": numerator / denominator if denominator else 0.0,
    }


def _ordered_services(groups: list[dict], key: Callable[[dict], object]) -> list[str]:
    ordered = sorted(
        (group for group in groups if group["severity"] in {"WARNING", "ERROR", "CRITICAL"}),
        key=key,
    )
    services = []
    for group in ordered:
        if group["service_name"] not in services:
            services.append(group["service_name"])
    return services


def _evaluate_split(seeds: tuple[int, ...], scenarios: tuple[str, ...]) -> dict:
    root = Path(__file__).resolve().parents[2]
    graph = DependencyGraph.from_file(root / "datasets/synthetic/dependencies.json")
    engine = InvestigationEngine(graph=graph)
    detector = StatisticalAnomalyDetector()

    scored_services = []
    scored_mechanisms = []
    multi_expected = 0
    multi_recalled = 0
    multi_mechanisms_expected = 0
    multi_mechanisms_recalled = 0
    incident_count = incident_abstentions = 0
    healthy_count = healthy_false_positives = 0
    ambiguous_count = ambiguous_abstentions = 0
    unseen_count = unseen_abstentions = 0
    malformed_count = malformed_detected = 0
    duplicate_count = duplicate_events_aggregated = duplicate_events_seen = 0
    traceable = total_evidence_ids = 0
    latencies = []
    baseline_hits = {
        name: 0 for name in (
            "earliest_error", "most_frequent_error", "highest_severity", "anomaly_only", "dependency_only"
        )
    }

    for seed in seeds:
        generator = SyntheticDatasetGenerator(seed=seed)
        for scenario in scenarios:
            records, ground_truth = generator.generate(scenario)
            # Only telemetry reaches the investigator. Ground truth stays in this evaluation scope.
            telemetry = json.dumps(records)
            event_ids = {record.get("event_id") for record in records}
            started = time.perf_counter()
            report = engine.investigate(telemetry)
            latencies.append((time.perf_counter() - started) * 1000)
            ranked_services = list(dict.fromkeys(
                candidate.service_name for candidate in report.ranked_candidates
            ))
            ranked_mechanisms = [candidate.root_cause for candidate in report.ranked_candidates]
            expected_services = ground_truth["expected_root_cause_services"]
            expected_mechanisms = [
                item["cause"] for item in ground_truth["expected_root_causes"]
            ]

            if expected_services:
                scored_services.append((expected_services, ranked_services))
                scored_mechanisms.append((expected_mechanisms, ranked_mechanisms))
                incident_count += 1
                incident_abstentions += report.status == "inconclusive"
                if len(expected_services) > 1:
                    multi_expected += len(expected_services)
                    multi_recalled += sum(service in ranked_services[:3] for service in expected_services)
                    multi_mechanisms_expected += len(expected_mechanisms)
                    multi_mechanisms_recalled += sum(
                        mechanism in ranked_mechanisms[:3] for mechanism in expected_mechanisms
                    )

            if scenario == "healthy":
                healthy_count += 1
                healthy_false_positives += report.status == "localized"
            if scenario == "ambiguous":
                ambiguous_count += 1
                ambiguous_abstentions += report.status == "inconclusive"
            if scenario == "unseen_failure":
                unseen_count += 1
                unseen_abstentions += report.status == "inconclusive"
            if scenario == "malformed":
                malformed_count += 1
                malformed_detected += any(issue.code == "invalid_record" for issue in report.validation_issues)

            for candidate in report.ranked_candidates:
                for evidence in candidate.evidence:
                    total_evidence_ids += len(evidence.event_ids)
                    traceable += sum(event_id in event_ids for event_id in evidence.event_ids)

            events, _ = ingest_text(telemetry)
            groups = aggregate_events(events)
            affected_services = {
                event.service_name for event in events
                if event.severity in {"WARNING", "ERROR", "CRITICAL"}
            }
            if scenario == "duplicate_logs":
                duplicate_count += 1
                duplicate_events_seen += len(events)
                duplicate_events_aggregated += max(0, len(events) - len(groups))
            anomalies = detector.detect(events, groups)
            baselines = {
                "earliest_error": _ordered_services(groups, lambda group: group["first_seen"]),
                "most_frequent_error": _ordered_services(groups, lambda group: -group["count"]),
                "highest_severity": _ordered_services(
                    groups, lambda group: ({"CRITICAL": 0, "ERROR": 1, "WARNING": 2}.get(group["severity"], 3), group["first_seen"])
                ),
                "anomaly_only": list(dict.fromkeys(
                    anomaly.group_key[0]
                    for anomaly in sorted(anomalies, key=lambda item: item.strength, reverse=True)
                )),
                "dependency_only": _ordered_services(
                    groups,
                    lambda group, affected=affected_services, topology=graph: (
                        -topology.proximity(
                            group["service_name"],
                            affected,
                        ),
                        group["first_seen"],
                    ),
                ),
            }
            for name, services in baselines.items():
                if expected_services and services and services[0] in expected_services:
                    baseline_hits[name] += 1

    denominator = len(scored_services)
    service_top1_hits = sum(
        bool(services and services[0] in expected) for expected, services in scored_services
    )
    service_top3_hits = sum(
        any(service in expected for service in services[:3])
        for expected, services in scored_services
    )
    service_reciprocal_ranks = [
        max((1 / (services.index(service) + 1) for service in expected if service in services), default=0.0)
        for expected, services in scored_services
    ]
    mechanism_top1_hits = sum(
        bool(mechanisms and mechanisms[0] in expected)
        for expected, mechanisms in scored_mechanisms
    )
    mechanism_top3_hits = sum(
        any(mechanism in expected for mechanism in mechanisms[:3])
        for expected, mechanisms in scored_mechanisms
    )
    mechanism_reciprocal_ranks = [
        max(
            (1 / (mechanisms.index(mechanism) + 1)
             for mechanism in expected if mechanism in mechanisms),
            default=0.0,
        )
        for expected, mechanisms in scored_mechanisms
    ]
    return {
        "instance_count": len(seeds) * len(scenarios),
        "seed_count": len(seeds),
        "root_cause_case_count": denominator,
        "root_cause_service_top1": _rate(service_top1_hits, denominator),
        "root_cause_service_top3": _rate(service_top3_hits, denominator),
        "service_mean_reciprocal_rank": (
            statistics.mean(service_reciprocal_ranks) if service_reciprocal_ranks else 0.0
        ),
        "failure_mechanism_top1": _rate(mechanism_top1_hits, denominator),
        "failure_mechanism_top3": _rate(mechanism_top3_hits, denominator),
        "failure_mechanism_mean_reciprocal_rank": (
            statistics.mean(mechanism_reciprocal_ranks) if mechanism_reciprocal_ranks else 0.0
        ),
        "incident_abstention_rate": _rate(incident_abstentions, incident_count),
        "simultaneous_root_cause_recall_at_3": _rate(multi_recalled, multi_expected),
        "simultaneous_mechanism_recall_at_3": _rate(
            multi_mechanisms_recalled, multi_mechanisms_expected
        ),
        "healthy_false_positive_rate": _rate(healthy_false_positives, healthy_count),
        "ambiguous_abstention_rate": _rate(ambiguous_abstentions, ambiguous_count),
        "unseen_failure_abstention_rate": _rate(unseen_abstentions, unseen_count),
        "malformed_record_detection_rate": _rate(malformed_detected, malformed_count),
        "duplicate_event_aggregation": {
            "aggregated_records": duplicate_events_aggregated,
            "input_records": duplicate_events_seen,
            "scenario_count": duplicate_count,
        },
        "evidence_id_traceability": _rate(traceable, total_evidence_ids),
        "latency_ms": {
            "median": statistics.median(latencies) if latencies else 0.0,
            "p95": sorted(latencies)[max(0, ceil(len(latencies) * 0.95) - 1)] if latencies else 0.0,
        },
        "baseline_top1_hits": {
            name: _rate(hits, denominator) for name, hits in baseline_hits.items()
        },
    }


def run_evaluation() -> dict:
    scenarios = tuple(SCENARIOS)
    held_out_scenarios = scenarios
    dev_scenarios = scenarios
    return {
        "methodology": (
            "Synthetic regression benchmark only. No model is fitted; labels are never sent to "
            "the investigation engine. Odd held-out seeds use alternate, lexically unseen failure "
            "messages. Results are not evidence of production generalization."
        ),
        "development": _evaluate_split(DEV_SEEDS, dev_scenarios),
        "held_out_synthetic": _evaluate_split(HELD_OUT_SEEDS, held_out_scenarios),
    }
