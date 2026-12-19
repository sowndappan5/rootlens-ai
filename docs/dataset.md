# Synthetic dataset

Regenerate development fixtures with:

```powershell
uv run python scripts/generate_synthetic_data.py
```

Each `.json` file contains only synthetic telemetry. Its `.ground_truth.json` companion is an evaluator artifact and must never be passed to inference or exposed by the scenarios API.

The generator is deterministic for `(seed, scenario)`. Even development seeds use familiar messages; odd seeds choose alternate, lexically less familiar descriptions for the six single-cause categories. Timing jitter and background warnings are seeded. Ground truth contains expected cause/service labels separately.

Scenario families cover six single incidents, healthy systems with persistent low-volume noise, simultaneous causes, ambiguous sparse evidence, duplicate bursts, malformed records, distractor errors, and an unseen queue failure. The synthetic heldout split is a regression check only: topology/timing remain generated from the same code and are not representative of production.

Never use synthetic scores as an external benchmark claim. New scenarios should avoid encoding the target cause name as the only clue and should add a case-level expected result before adding model-specific tuning.
