# Architecture

The current engine is a local modular monolith. Planned components below are not represented as implemented features.

```mermaid
flowchart TD
    U[JSON / JSONL / structured text] --> I[Ingestion]
    I --> V[Validate and normalize]
    V --> L[Canonical log events]
    L --> G[Template grouping and aggregation]
    G --> A[Fixed-bin median/MAD burst detector]
    D[Configured dependency graph] --> R[Candidate ranking]
    A --> T[Temporal ordering]
    T --> R
    R --> E[Evidence references and abstention]
    E --> X[Investigation report]
    X --> API[FastAPI] --> UI[React UI]
    M[Future metrics / traces / changes] -. planned .-> T
    AG[Future bounded read-only investigator] -. planned .-> E
```

## Current module responsibilities

- `schemas`: canonical log and report types.
- `ingestion`: JSON, JSONL, structured text conversion, UTC timestamp and validation issues.
- `log_analysis`: templates and duplicate grouping with source event IDs.
- `anomaly_detection`: fixed-width event count bins with median/MAD comparison; abstains for short/sparse observations.
- `correlation`: temporal precedence heuristic, not causal inference.
- `dependency_graph`: NetworkX graph. An edge `service -> dependency` means the source calls the target; an affected caller can reach its failing dependency.
- `ranking`: factor-based ranking; narrow diagnostic rules label known mechanisms, otherwise return an unclassified candidate.
- `investigation`: orchestrates the local pipeline, emits traceable evidence and abstains for unclassified causes.
- `api`: FastAPI endpoints only; it does not own algorithm behavior.
- `frontend`: select synthetic data/upload telemetry, display report, evidence, and limitations.

## Data flow and dependency direction

1. Ingestion returns canonical records plus indexed validation issues.
2. Aggregation groups records by service/template and retains original event IDs.
3. The detector bins warning/error groups across the observed time span; it does not infer a production baseline from unlabelled history.
4. Temporal and configured graph evidence contribute factors; graph self-membership is excluded.
5. Narrow rule-based mechanism labels are applied only for specific evidence. Unknown wording stays unclassified and yields an inconclusive report.
6. Reports expose event references and heuristics, not calibrated causal probabilities.

## Extension interfaces

Keep detector APIs replaceable and engine models stable. New adapters should return canonical records and validation issues. Rankers should accept explicit anomaly/group/topology context and preserve evidence IDs. Keep network/storage/agent interfaces out of the deterministic core.

## Reliability constraints and limitations

Correlation is not causation. The graph is manually configured and graph direction is only as good as the supplied topology. The current report verifier only preserves references; it is not an independent semantic evidence verifier. Metrics, spans, change events, persistence, agent tools, redaction, and production authorization are planned rather than current.
