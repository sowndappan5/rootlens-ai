# Evaluation

Run:

```powershell
uv run python scripts/run_evaluation.py
```

Metrics:

- Top-1 and Top-3 root-cause localization
- Mean Reciprocal Rank
- Healthy false-positive rate
- Ambiguous abstention rate
- Investigation latency
- Evidence traceability by event ID

Baselines include earliest error, most frequent error, highest severity, and anomaly-only ranking. The baseline scripts currently calculate the proposed engine; baseline implementation is a future code-contribution opportunity.

Development and held-out scenarios must remain separate before release-quality benchmark claims.
