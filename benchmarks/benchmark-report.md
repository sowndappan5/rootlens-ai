# Synthetic regression benchmark

Reproduce the full results (including runtime measurements) with:

```powershell
uv run python scripts/run_evaluation.py --output benchmarks/latest-results.json
```

`latest-results.json` is a checked-in output from the same runner. Latency varies by host and run; all other current counters are deterministic.

## Dataset and protocol

There are 13 scenario families: six single-failure types, healthy with persistent background warnings, simultaneous cache/payment incidents, ambiguous sparse evidence, duplicate bursts, malformed records, unrelated distractors, and an unrecognized queue failure. Development uses seed 2026; the synthetic holdout uses seeds 101 and 211. Odd held-out seeds select alternate failure descriptions. Ground-truth labels are kept separate and are only read by the evaluator after investigation. No model is fitted.

This is a small synthetic regression suite, not an external benchmark. The scenarios share generator topology and timing assumptions, and the holdout varies wording rather than system/data-generating process. Accordingly, service localization is deliberately measured separately from named failure-mechanism localization and report abstention.

## Results from the current run

| Metric | Development | Synthetic holdout |
|---|---:|---:|
| Cases | 13 | 26 |
| Root-cause service Top-1 / Top-3 | 8/8 (100%) / 8/8 (100%) | 16/16 (100%) / 16/16 (100%) |
| Failure mechanism Top-1 / Top-3 | 8/8 (100%) / 8/8 (100%) | 4/16 (25%) / 4/16 (25%) |
| Failure mechanism MRR | 1.00 | 0.25 |
| Incident report abstention | 0/8 (0%) | 12/16 (75%) |
| Simultaneous cause service recall@3 | 2/2 (100%) | 4/4 (100%) |
| Simultaneous mechanism recall@3 | 2/2 (100%) | 4/4 (100%) |
| Healthy false-positive rate | 0/1 (0%) | 0/2 (0%) |
| Ambiguous abstention | 1/1 (100%) | 2/2 (100%) |
| Unseen queue-pattern abstention | 1/1 (100%) | 2/2 (100%) |
| Malformed record detection | 1/1 (100%) | 2/2 (100%) |
| Evidence ID traceability | 235/235 (100%) | 470/470 (100%) |
| Most-frequent-error service Top-1 baseline | 8/8 (100%) | 16/16 (100%) |
| Highest-severity service Top-1 baseline | 7/8 (87.5%) | 14/16 (87.5%) |
| Earliest-error service Top-1 baseline | 1/8 (12.5%) | 2/16 (12.5%) |
| Anomaly-only service Top-1 baseline | 8/8 (100%) | 16/16 (100%) |
| Dependency-only service Top-1 baseline | 8/8 (100%) | 16/16 (100%) |

The top service score does not mean the report localized a known mechanism. On alternate-wording holdout cases, the engine usually returns a service candidate but abstains from assigning a known failure mechanism. The high service score is also matched by the most-frequent baseline; this benchmark provides no evidence of improvement over that baseline.

## Limitations

The suite is too small and shares the same synthetic world across splits. It does not measure causal correctness, generalization to real systems, metrics/traces, impact, memory, or end-to-end HTTP latency. Mechanism performance falls to 25% on alternate wording, which is an important failure result rather than something to tune away using the holdout. Use independent incident families and externally validated data before making quality claims.
