from __future__ import annotations

import json
import time
from pathlib import Path

from rootlens.dataset.generator import CAUSES, SCENARIOS, SyntheticDatasetGenerator
from rootlens.dependency_graph.graph import DependencyGraph
from rootlens.investigation.engine import InvestigationEngine


def run_evaluation() -> dict:
    root = Path(__file__).resolve().parents[2]
    graph = DependencyGraph.from_file(root / "datasets/synthetic/dependencies.json")
    engine = InvestigationEngine(graph=graph)
    generator = SyntheticDatasetGenerator(seed=2027)
    correct_top1 = 0
    correct_top3 = 0
    reciprocal_ranks = []
    healthy_false_positives = 0
    ambiguous_abstentions = 0
    latencies = []
    incident_scenarios = [name for name in SCENARIOS if name in CAUSES]

    for scenario in SCENARIOS:
        records, truth = generator.generate(scenario)
        telemetry = json.dumps(records)
        started = time.perf_counter()
        report = engine.investigate(telemetry)
        latencies.append((time.perf_counter() - started) * 1000)
        if scenario in CAUSES:
            expected = truth["known_injected_failure"]
            candidates = [candidate.root_cause for candidate in report.ranked_candidates]
            if candidates and candidates[0] == expected:
                correct_top1 += 1
            if expected in candidates[:3]:
                correct_top3 += 1
            reciprocal_ranks.append(1 / (candidates.index(expected) + 1) if expected in candidates else 0)
        elif scenario == "healthy" and report.status == "localized":
            healthy_false_positives += 1
        elif scenario == "ambiguous" and report.status == "inconclusive":
            ambiguous_abstentions += 1

    count = len(incident_scenarios)
    return {
        "scenario_count": len(SCENARIOS),
        "incident_scenario_count": count,
        "top1_accuracy": correct_top1 / count,
        "top3_accuracy": correct_top3 / count,
        "mean_reciprocal_rank": sum(reciprocal_ranks) / len(reciprocal_ranks),
        "healthy_false_positive_rate": healthy_false_positives,
        "ambiguous_abstention_rate": ambiguous_abstentions,
        "mean_latency_ms": sum(latencies) / len(latencies),
    }
