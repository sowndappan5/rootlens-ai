# Architecture

```mermaid
flowchart TD
    Input[JSON / JSONL / plain text] --> Ingestion
    Ingestion --> Validation
    Validation --> Canonical[CanonicalEvent records]
    Canonical --> Aggregation
    Aggregation --> Anomaly[Anomaly groups]
    Canonical --> Temporal
    Anomaly --> Temporal
    Temporal --> Rank
    Graph[DependencyGraph] --> Rank
    Rank --> Report
```

## Components

- `ingestion`: format conversion and validation
- `log_analysis`: template grouping and duplicate aggregation
- `anomaly_detection`: extensible statistical detection
- `correlation`: temporal relationship calculations
- `dependency_graph`: directed NetworkX graph
- `ranking`: factor scores and human-readable explanations
- `investigation`: pipeline orchestration
- `api`: HTTP boundary

## Interfaces

Detectors should return anomaly objects for groups. Rankers should accept anomaly, group, temporal, graph, and affected-service inputs. Future adapters must preserve event IDs.

## Error handling

Invalid records become validation issues and remain visible in reports. Empty input returns an explicit issue. API uploads reject unsupported formats and excessive sizes.
