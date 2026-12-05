from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from rootlens.dataset.generator import SCENARIOS, SyntheticDatasetGenerator
from rootlens.dependency_graph.graph import DependencyGraph
from rootlens.investigation.engine import InvestigationEngine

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
    records, ground_truth = SyntheticDatasetGenerator().generate(scenario_id)
    return {
        "scenario_id": scenario_id,
        "synthetic": True,
        "record_count": len(records),
        "records": records,
        "ground_truth": ground_truth,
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
