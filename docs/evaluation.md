# Evaluation protocol

Run the deterministic synthetic regression benchmark and save its raw output:

```powershell
uv run python scripts/run_evaluation.py --output benchmarks/latest-results.json
```

## Leakage controls and split

The engine receives only serialized telemetry records. The generator returns ground truth separately, and the evaluator scores it only after the report is produced. No estimator is trained. The development split uses seed `2026`; the synthetic holdout uses seeds `101` and `211`, which select alternate wording for the six single-cause fixtures. Event IDs include the seed. Multiple causes, background noise, healthy, ambiguous, malformed, duplicate, distractor, and unseen-pattern cases are included in both splits.

The splits are public synthetic regression fixtures, not independent production data. The alternate messages still share the same generated service topology and fault timing. High service-localization results must not be interpreted as proof of generalization or as a causal finding.

## Metrics

The runner reports numerators and denominators for Top-1/Top-3 service localization and failure-mechanism localization, MRR, simultaneous-cause recall@3, incident abstention, healthy false-positive rate, ambiguous/unseen abstention, malformed-record detection, evidence-ID traceability, latency percentiles, and baseline service Top-1 rates.

Baselines use the same cases: earliest error group, most frequent error group, highest-severity error group, anomaly-only ordering, and dependency-only ordering. These simple baselines are important: if the proposed engine ties or trails them, the project must say so.

## Interpretation limits

- The expected labels are synthetic and scenario families are tiny.
- Service localization is measured separately from failure-mechanism classification.
- Top-1 service ranking does not establish root cause or correctness of explanation.
- Latency is local in-process engine time, not API/upload/network latency.
- The current evaluator does not measure memory or human time saved.
- External benchmark data must be checked for licensing, resource requirements, split contamination, and redistribution terms before use.

Actual measurements are regenerated in `benchmarks/benchmark-report.md`; do not manually copy old numbers into claims.
