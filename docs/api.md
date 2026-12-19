# API

OpenAPI documentation is available at `/docs` and `/openapi.json`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | liveness |
| GET | `/api/v1/scenarios` | list synthetic scenarios |
| GET | `/api/v1/scenarios/{scenario_id}` | retrieve synthetic records (never ground-truth labels) |
| POST | `/api/v1/investigate` | investigate JSON telemetry string |
| POST | `/api/v1/investigate/upload` | investigate an uploaded file |

Uploads accept `.json`, `.jsonl`, `.log`, and `.txt`, with a 5 MB limit.

Investigation reports include status, event counts, affected services, ranked candidates, evidence timeline, graph relationships, next steps, limitations, validation issues, and duration.

The `.ground_truth.json` fixtures are evaluator-only artifacts. The scenarios API intentionally omits labels to prevent accidental evaluation leakage.
