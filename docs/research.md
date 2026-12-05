# Phase 0 research

## Verified findings

- Microsoft OpenRCA is a public MIT-licensed benchmark for LLM RCA. It requires substantial storage and 32 GB memory according to the repository and is designed to evaluate research datasets rather than serve as a lightweight runtime.
- RCAEval is a public MIT-licensed benchmark suite and research resource. It is not adopted as a runtime dependency.
- Drain3 is MIT-licensed, supports streaming and template mining, and requires Python 3.7+. The MVP uses a smaller built-in masking implementation to avoid dependency and state complexity; Drain3 remains a future replacement adapter.
- OpenTelemetry defines canonical logs, traces, metrics, resources, and trace context. It is a format and integration target, not a local RCA engine.

Sources should be rechecked before any release because repository state and licenses may change.

## Approaches and limitations

Log template mining reduces variable-text noise. Statistical baselines can detect frequency shifts but cannot prove root cause. Temporal ordering may indicate propagation but suffers clock skew and delayed symptoms. Dependency graphs provide plausible paths but require accurate configuration. LLM-only investigation can hallucinate without strong evidence grounding and may expose sensitive telemetry.

## Engineering assumptions

- Synthetic incident data is sufficient for validating pipeline mechanics.
- Median-based or frequency-change detection is understandable for an MVP.
- NetworkX provides enough graph capability for 8 GB machines.
- SQLite is unnecessary until persistent history is implemented.

## Unvalidated hypotheses

- Dependency-aware scoring will improve real incident localization.
- Template matching will generalize across production log formats.
- The baseline candidate taxonomy will provide useful contributor extension points.
