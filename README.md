 # RootLens AI

Evidence-driven incident investigation for distributed software systems.

RootLens AI accepts JSON, JSON Lines, or structured plain-text logs, normalizes events, extracts repeated templates, detects abnormal error-frequency shifts, correlates events temporally, uses a service dependency graph, and produces ranked, evidence-linked candidates. The baseline is deterministic and runs entirely locally.

## Implemented MVP

- Canonical telemetry validation and normalization
- JSON, JSONL, and structured plain-text ingestion
- Template extraction and duplicate event aggregation
- Explainable frequency-based anomaly detection
- Temporal precedence and NetworkX dependency analysis
- Ranked candidates with factor scores and event IDs
- Inconclusive handling for healthy or ambiguous telemetry
- FastAPI endpoints and OpenAPI documentation
- React/TypeScript/Vite investigation interface
- Six injected incident scenarios plus healthy, duplicate, malformed, and ambiguous cases
- Reproducible benchmark and baseline test suite

## Quick start

Prerequisites: Python 3.11+, Node.js 20+, npm.

```powershell
uv sync --group dev
uv run python scripts/generate_synthetic_data.py
uv run uvicorn rootlens.api.app:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The API documentation is at `http://127.0.0.1:8000/docs`.

## Example API call

```powershell
$records = Get-Content datasets/synthetic/database_pool_exhaustion.json -Raw | ConvertFrom-Json
$body = @{ telemetry = ($records.records | ConvertTo-Json -Depth 10); window_seconds = 300 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/investigate -ContentType application/json -Body $body
```

## Verification

Backend tests: `uv run pytest -q`

Frontend build: `cd frontend; npm run build`

Benchmark: `uv run python scripts/run_evaluation.py`

Current synthetic results from this workspace:

| Metric | Result |
|---|---:|
| Top-1 accuracy | 100% |
| Top-3 accuracy | 100% |
| Mean Reciprocal Rank | 1.0 |
| Healthy false-positive rate | 0% |
| Ambiguous abstention rate | 100% |
| Mean investigation latency | 0.67 ms |

These results measure only the included synthetic dataset and must not be presented as real-world performance.

## Architecture

```mermaid
flowchart LR
    I[Telemetry input] --> V[Validation]
    V --> N[Normalization]
    N --> P[Parsing and grouping]
    P --> A[Anomaly detection]
    A --> T[Temporal correlation]
    T --> D[Dependency graph]
    D --> C[Candidate generation]
    C --> R[Explainable ranking]
    R --> E[Evidence verification]
    E --> X[Investigation report]
```

## Limitations

- Correlation does not establish causation.
- Scores are heuristic and uncalibrated.
- Synthetic ground truth does not represent production distributions.
- There is no metrics/traces ingestion or persistent storage yet.
- The candidate taxonomy is intentionally limited.

See `docs/limitations.md` and `docs/roadmap.md` for planned work.

## Repository documentation

Architecture, algorithms, API, dataset, evaluation, research, security, learning, and contributor guidance are in `docs/`.

## License

Licensed under the Apache License 2.0. Copyright 2026 Sowndappan S.