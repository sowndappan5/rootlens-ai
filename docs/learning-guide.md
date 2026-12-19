# Learning guide

## Observability

Logs describe discrete events, metrics describe sampled values, and traces describe request paths. RootLens currently consumes logs and optionally trace identifiers; it does not ingest metrics or reconstruct spans.

## Distributed failures

Failure may propagate from a database or dependency to upstream callers. That propagation can create symptoms at many services. Graph edges identify possible paths but do not prove which path caused the incident.

## Anomaly detection

The hardened MVP uses fixed-width 30-second bins. For one service/template, it calculates the median and median absolute deviation (MAD) among bins excluding the peak bin. A repeated peak must beat both a minimum excess and the robust deviation threshold. At least four bins and repeated evidence are required; short inputs abstain. A MAD-derived score is still a heuristic, not confidence.

## Temporal correlation

Temporal ordering can narrow candidates but clock skew and queue delays can reverse or obscure the onset. It must not be presented as causation.

## Dependency graphs

NetworkX uses edges from caller to dependency. A candidate dependency can be supported by impacted callers with a directed path to it. Self-membership is excluded. Reachability is topology compatibility, not proof of causation.

## Root cause localization

Localization ranks plausible components or failures. It is distinct from remediation, and every claim should reference event evidence.

## Causal reasoning limitations

Correlation and graph reachability are not causal effects. Stronger systems require interventions, experimental data, or causal assumptions validated by domain knowledge.

## AI evaluation

Top-1, Top-3, MRR, false-positive rate, abstention, latency, and traceability answer different questions. A synthetic score cannot establish real-world quality.

## Agentic investigation

Future agents should use bounded, read-only tools, verify candidates, seek contradictory evidence, and abstain when evidence is insufficient. These capabilities are planned and are not implemented yet.
