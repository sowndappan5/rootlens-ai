# Learning guide

## Observability

Logs describe discrete events, metrics describe sampled values, and traces describe request paths. RootLens currently consumes logs and optionally trace identifiers; it does not ingest metrics or reconstruct spans.

## Distributed failures

Failure may propagate from a database or dependency to upstream callers. That propagation can create symptoms at many services. Graph edges identify possible paths but do not prove which path caused the incident.

## Anomaly detection

A rolling baseline compares recent behavior against a reference period. Median and robust deviation methods tolerate outliers. The MVP uses a midpoint error-frequency ratio for simplicity.

## Temporal correlation

Temporal ordering can narrow candidates but clock skew and queue delays can reverse or obscure the onset. It must not be presented as causation.

## Dependency graphs

NetworkX represents a graph with directed edges from upstream to downstream. Shortest paths help describe proximity; cycles and disconnected components require careful interpretation.

## Root cause localization

Localization ranks plausible components or failures. It is distinct from remediation, and every claim should reference event evidence.

## Causal reasoning limitations

Correlation and graph reachability are not causal effects. Stronger systems require interventions, experimental data, or causal assumptions validated by domain knowledge.

## AI evaluation

Top-1, Top-3, MRR, false-positive rate, abstention, latency, and traceability answer different questions. A synthetic score cannot establish real-world quality.

## Agentic investigation

Future agents should use bounded, read-only tools, verify candidates, seek contradictory evidence, and abstain when evidence is insufficient.
