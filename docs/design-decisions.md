# Design decisions

## Modular monolith

The core engine is a package with separate interfaces for ingestion, aggregation, anomaly detection, correlation, graph analysis, ranking, and reporting. It is independent of HTTP and UI frameworks.

## Local-first deterministic baseline

The MVP avoids external APIs and large ML models. This improves reproducibility and privacy.

## Simple template masking

UUIDs, IP addresses, hexadecimal values, and decimal values are masked. Drain3 or another parser can replace this adapter later.

## Frequency-change detection

The baseline splits observations at the midpoint and compares post-incident versus pre-incident error frequency. This is explainable and low-cost but sensitive to input-window choice.

## Heuristic ranking

Score = 0.35 anomaly strength + 0.25 temporal precedence + 0.20 dependency proximity + 0.10 severity + 0.10 frequency. Scores are not probabilities.

## Abstention

A report is inconclusive when no candidate reaches the 0.35 localization threshold or no abnormal evidence is found.

## UTC timestamps

Naive timestamps are interpreted as UTC. Aware timestamps are converted to UTC. Invalid timestamps remain validation issues and are not silently discarded.
