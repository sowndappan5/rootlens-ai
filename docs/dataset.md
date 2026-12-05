# Synthetic dataset

Generate with:

```powershell
uv run python scripts/generate_synthetic_data.py
```

Generated JSON files are synthetic and include records plus separate ground-truth JSON files.

## Categories

Database pool exhaustion, payment timeout, cache failure, authentication failure, dependency connectivity failure, application configuration failure, healthy system, multiple failures, ambiguous evidence, duplicate logs, malformed telemetry, and distractor errors.

The generator uses deterministic seeds and timestamped UTC data. Ground truth must not be passed to the investigation engine.
