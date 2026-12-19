# Design decisions

## Modular monolith

The core engine is a package with separate interfaces for ingestion, aggregation, anomaly detection, correlation, graph analysis, ranking, and reporting. It is independent of HTTP and UI frameworks.

## Local-first deterministic baseline

The MVP avoids external APIs and large ML models. This improves reproducibility and privacy.

## Simple template masking

UUIDs, IP addresses, hexadecimal values, and decimal values are masked. Drain3 or another parser can replace this adapter later.

## Fixed-bin robust burst detection

The detector compares a peak 30-second bin against the median/MAD of other bins. It requires minimum duration and repeated evidence, and abstains when observations are sparse. It is still a log burst detector, not a general baseline learner.

## Heuristic ranking

Score = 0.35 anomaly strength + 0.25 temporal precedence + 0.20 dependency proximity + 0.10 severity + 0.10 frequency. Scores are not probabilities.

## Conservative classification and abstention

Cause labels require specific diagnostic phrases. Unknown patterns can remain ranked for investigation but the report is inconclusive rather than assigning a familiar cause by substring.

## Dependency direction

An edge `caller -> dependency` follows the existing dependency configuration. A candidate service is supported by affected callers that depend on it. Its own presence among affected services does not grant graph score.

## UTC timestamps

Naive timestamps are interpreted as UTC. Aware timestamps are converted to UTC. Invalid timestamps remain validation issues and are not silently discarded.
