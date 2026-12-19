from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from rootlens.dataset.generator import SCENARIOS, SyntheticDatasetGenerator
from rootlens.dependency_graph.graph import DependencyGraph
from rootlens.investigation.engine import InvestigationEngine
from rootlens.project_analysis import (
    MAX_PROJECT_REQUEST_BYTES,
    ExternalProviderError,
    ProjectAnalysisRequest,
    ProjectInputError,
    llm_is_configured,
)
from rootlens.project_analysis import (
    analyze_project as run_project_analysis,
)

ROOT = Path(__file__).resolve().parents[3]
GRAPH_PATH = ROOT / "datasets" / "synthetic" / "dependencies.json"
GRAPH = DependencyGraph.from_file(GRAPH_PATH)
ENGINE = InvestigationEngine(graph=GRAPH)

app = FastAPI(
    title="RootLens AI",
    version="0.1.0",
    description="Evidence-driven, deterministic incident investigation API.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class InvestigationRequest(BaseModel):
    telemetry: str = Field(min_length=1, max_length=5_000_000)
    window_seconds: int = Field(default=300, ge=1, le=3600)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "rootlens-ai"}


@app.get("/api/v1/scenarios")
def scenarios() -> dict:
    return {"scenarios": list(SCENARIOS)}


@app.get("/api/v1/scenarios/{scenario_id}")
def get_scenario(scenario_id: str) -> dict:
    if scenario_id not in SCENARIOS:
        raise HTTPException(status_code=404, detail="Scenario not found")
    records, _ground_truth = SyntheticDatasetGenerator().generate(scenario_id)
    return {
        "scenario_id": scenario_id,
        "synthetic": True,
        "record_count": len(records),
        "records": records,
    }


@app.post("/api/v1/investigate")
def investigate(request: InvestigationRequest):
    return ENGINE.investigate(request.telemetry, request.window_seconds)


@app.post("/api/v1/investigate/upload")
async def investigate_upload(file: UploadFile):
    if not file.filename or not file.filename.lower().endswith((".json", ".jsonl", ".log", ".txt")):
        raise HTTPException(status_code=415, detail="Unsupported file type")
    content = await file.read(5_000_001)
    if len(content) > 5_000_000:
        raise HTTPException(status_code=413, detail="Upload exceeds the 5 MB limit")
    if not content:
        raise HTTPException(status_code=422, detail="Uploaded file is empty")
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=422, detail="Uploaded file must contain UTF-8 text")
    return ENGINE.investigate(text)


@app.get("/api/v1/project/llm-status")
def project_llm_status() -> dict:
    try:
        configured = llm_is_configured()
    except ExternalProviderError as exc:
        return {"configured": False, "configuration_error": str(exc)}
    return {"configured": configured}


@app.post("/api/v1/project/analyze")
async def analyze_project(request: Request):
    origin = request.headers.get("origin")
    if origin and origin not in {"http://localhost:5173", "http://127.0.0.1:5173"}:
        raise HTTPException(status_code=403, detail="Project analysis is restricted to the local web frontend.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_PROJECT_REQUEST_BYTES:
            raise HTTPException(status_code=413, detail="Encoded project analysis request exceeds the 11 MB limit.")
        body.extend(chunk)
    try:
        payload = ProjectAnalysisRequest.model_validate_json(bytes(body))
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=exc.errors(include_input=False, include_context=False),
        ) from exc
    try:
        return await run_in_threadpool(run_project_analysis, payload)
    except ProjectInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ExternalProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
