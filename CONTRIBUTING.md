# Contributing

## Setup

```powershell
uv sync --group dev
cd frontend
npm install
```

Run `uv run pytest -q`, `uv run ruff check .`, and `npm run build`.

## Repository structure

- `src/rootlens/`: framework-independent investigation engine and API
- `frontend/`: React user interface
- `datasets/synthetic/`: reproducible generated telemetry
- `benchmarks/`: benchmark outputs
- `tests/`: unit, integration, and evaluation tests
- `docs/`: architecture and project documentation

## Standards

- Keep core engine independent of FastAPI and frontend code.
- Use type hints and Pydantic models at API boundaries.
- Preserve event ID traceability.
- Add tests for behavior changes.
- Do not present heuristics as calibrated probabilities.
- Do not commit secrets or generated credentials.

## Branches and commits

Use concise branches such as `feature/trace-ingestion`, `fix/upload-validation`, or `docs/algorithm-guide`. Use imperative commit summaries and keep commits focused.

## Pull requests

Describe motivation, implementation, tests, and known limitations. Include benchmark changes where algorithms are modified. No remote repository, issue, or PR should be created without authorization.

## AI-generated contributions

Disclose substantial AI assistance in the PR description. Contributors remain responsible for validating correctness, licensing, privacy, and test coverage. Never feed secrets or private telemetry into external models.
