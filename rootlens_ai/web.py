"""Local web interface for running RootLens AI investigations."""

import io
import os
import re
import stat
import tempfile
import uuid
import zipfile
from pathlib import Path
from typing import Annotated, BinaryIO, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.staticfiles import StaticFiles
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field, model_validator

from rootlens_ai.evidence_sources import ExternalSourceName
from rootlens_ai.intake import IncidentContext
from rootlens_ai.investigation_graph import analyze_incident

_STATIC_DIR = Path(__file__).parent / "static"
_MAX_PROJECT_ARCHIVE_BYTES = 20 * 1024 * 1024
_MAX_PROJECT_EXTRACTED_BYTES = 100 * 1024 * 1024
_MAX_PROJECT_FILES = 5_000
_MAX_PROJECT_SESSIONS = 10
_PROJECTS: dict[str, tempfile.TemporaryDirectory[str]] = {}

load_dotenv()


class InvestigationRequest(BaseModel):
    incident_description: str = Field(default="", max_length=10_000)
    functionality_failed: str = Field(default="", max_length=10_000)
    expected_behavior: str = Field(default="", max_length=10_000)
    actual_behavior: str = Field(default="", max_length=10_000)
    environment: str = Field(default="", max_length=2_000)
    time_window_start: str = Field(default="", max_length=100)
    time_window_end: str = Field(default="", max_length=100)
    reproduction_steps: str = Field(default="", max_length=10_000)
    log_text: str = Field(default="", max_length=1_000_000)
    stack_trace_text: str = Field(default="", max_length=100_000)
    github_url: str = Field(default="", max_length=500)
    db_info: str = Field(default="", max_length=100_000)
    api_network_logs: str = Field(default="", max_length=100_000)
    other_notes: str = Field(default="", max_length=100_000)
    project_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    available_sources: list[Literal["code"]] = Field(default_factory=list)
    use_ai: bool = False

    @model_validator(mode="after")
    def require_incident_input(self):
        if not self.log_text.strip():
            raise ValueError("Application log text is required.")
        return self


def _safe_project_path(name: str, root: Path) -> Path:
    normalized = name.replace("\\", "/")
    if "\x00" in normalized or normalized.startswith("/") or re.match(
        r"^[A-Za-z]:",
        normalized,
    ):
        raise ValueError("Project archive contains an absolute path.")
    parts = normalized.split("/")
    reserved_names = {
        "aux",
        "con",
        "nul",
        "prn",
        *(f"com{number}" for number in range(1, 10)),
        *(f"lpt{number}" for number in range(1, 10)),
    }
    if any(
        part in {"", ".", ".."}
        or ":" in part
        or part.endswith((".", " "))
        or part.split(".", maxsplit=1)[0].casefold() in reserved_names
        for part in parts
    ):
        raise ValueError("Project archive contains an unsafe path.")
    destination = root.joinpath(*parts)
    if len(str(destination)) > 240 or not destination.is_relative_to(root):
        raise ValueError("Project archive contains an unsafe path.")
    return destination


def _extract_project_archive(archive: BinaryIO, root: Path) -> int:
    try:
        with zipfile.ZipFile(archive) as project_zip:
            members = project_zip.infolist()
            files = [member for member in members if not member.is_dir()]
            if len(files) > _MAX_PROJECT_FILES:
                raise ValueError(
                    f"Project ZIP may contain at most {_MAX_PROJECT_FILES} files."
                )
            total_size = sum(member.file_size for member in files)
            if total_size > _MAX_PROJECT_EXTRACTED_BYTES:
                raise ValueError(
                    "Uncompressed project ZIP exceeds the 100 MB size limit."
                )

            extracted_paths: set[str] = set()
            for member in members:
                member_name = member.filename.replace("\\", "/")
                if member.is_dir() and member_name.endswith("/"):
                    member_name = member_name[:-1]
                destination = _safe_project_path(member_name, root)
                if member.compress_type not in {
                    zipfile.ZIP_STORED,
                    zipfile.ZIP_DEFLATED,
                }:
                    raise ValueError(
                        "Project ZIP uses an unsupported compression method."
                    )
                normalized_path = destination.relative_to(root).as_posix()
                if normalized_path in extracted_paths:
                    raise ValueError("Project ZIP contains duplicate file paths.")
                extracted_paths.add(normalized_path)
                mode = member.external_attr >> 16
                if stat.S_ISLNK(mode):
                    raise ValueError("Project ZIP must not contain symbolic links.")
                if member.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                    continue
                destination.parent.mkdir(parents=True, exist_ok=True)
                with project_zip.open(member) as source, destination.open("wb") as target:
                    while chunk := source.read(64 * 1024):
                        target.write(chunk)
    except zipfile.BadZipFile as error:
        raise ValueError("Choose a valid .zip project archive.") from error
    except (NotImplementedError, RuntimeError) as error:
        raise ValueError(
            "Project ZIP is encrypted or uses an unsupported compression method."
        ) from error
    return len(files)


def _project_source_root(project: tempfile.TemporaryDirectory[str]) -> Path:
    root = Path(project.name)
    children = list(root.iterdir())
    if len(children) == 1 and children[0].is_dir():
        return children[0]
    return root


def _create_model() -> ChatOpenAI:
    api_key = os.getenv("ROOTLENS_AI_API_KEY") or os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail=(
                "AI analysis is enabled, but no provider key is configured. "
                "Set ROOTLENS_AI_API_KEY or GROQ_API_KEY on the server."
            ),
        )
    return ChatOpenAI(
        api_key=api_key,
        base_url=os.getenv(
            "ROOTLENS_AI_BASE_URL",
            "https://api.groq.com/openai/v1",
        ),
        model=os.getenv("ROOTLENS_AI_MODEL", "openai/gpt-oss-20b"),
    )


app = FastAPI(title="RootLens AI", docs_url=None, redoc_url=None)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _store_project_archive(archive: bytes, filename: str) -> dict[str, object]:
    if len(archive) > _MAX_PROJECT_ARCHIVE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Project ZIP must be 20 MB or smaller.",
        )
    project_id = uuid.uuid4().hex
    temporary_directory = tempfile.TemporaryDirectory(prefix="rootlens-project-")
    try:
        file_count = _extract_project_archive(
            io.BytesIO(archive),
            Path(temporary_directory.name),
        )
    except ValueError as error:
        temporary_directory.cleanup()
        raise HTTPException(status_code=422, detail=str(error)) from error
    if len(_PROJECTS) >= _MAX_PROJECT_SESSIONS:
        oldest_project_id = next(iter(_PROJECTS))
        oldest_project = _PROJECTS.pop(oldest_project_id)
        oldest_project.cleanup()
    _PROJECTS[project_id] = temporary_directory
    return {
        "project_id": project_id,
        "project_name": Path(filename or "project.zip").stem,
        "file_count": file_count,
    }


@app.post("/api/projects/upload")
async def upload_project(
    file: Annotated[UploadFile, File()],
) -> dict[str, object]:
    if Path(file.filename or "").suffix.casefold() != ".zip":
        raise HTTPException(status_code=422, detail="Choose a .zip project archive.")
    archive = await file.read(_MAX_PROJECT_ARCHIVE_BYTES + 1)
    await file.close()
    return _store_project_archive(archive, file.filename or "project.zip")


@app.get("/api/projects/{project_id}")
def get_project(project_id: str) -> dict[str, str]:
    project = _PROJECTS.get(project_id)
    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Uploaded project is no longer available; upload it again.",
        )
    return {"status": "available"}


async def _read_optional_text_upload(upload: UploadFile | None, max_bytes: int) -> str:
    if upload is None or not upload.filename:
        return ""
    raw = await upload.read(max_bytes + 1)
    await upload.close()
    if len(raw) > max_bytes:
        raise HTTPException(status_code=413, detail=f"Uploaded file {upload.filename} is too large.")
    return raw.decode("utf-8", errors="replace")


@app.post("/api/investigations")
async def investigate(http_request: Request) -> dict[str, object]:
    content_type = (http_request.headers.get("content-type") or "").lower()
    project_connection: dict[str, object] = {
        "type": "none",
        "github_url": None,
        "project_id": None,
        "project_name": None,
        "file_count": None,
    }
    source_root = None
    available_sources: list[ExternalSourceName] = []

    if "multipart/form-data" in content_type:
        form = await http_request.form()
        log_file = form.get("log_file")
        log_file_text = (
            await _read_optional_text_upload(log_file, 1_000_000)
            if hasattr(log_file, "read")
            else ""
        )
        log_text = (str(form.get("log_text") or "") or log_file_text).strip()
        if not log_text:
            raise HTTPException(
                status_code=422,
                detail="Application log is mandatory (provide log_text or log_file).",
            )

        stack_file = form.get("stack_trace_file")
        stack_file_text = (
            await _read_optional_text_upload(stack_file, 100_000)
            if hasattr(stack_file, "read")
            else ""
        )
        stack_trace_text = (str(form.get("stack_trace_text") or "") or stack_file_text).strip()

        github_url = str(form.get("github_url") or "").strip()
        project_id = str(form.get("project_id") or "").strip() or None
        project_zip = form.get("project_zip")
        if hasattr(project_zip, "read") and getattr(project_zip, "filename", None):
            if Path(project_zip.filename).suffix.casefold() != ".zip":
                raise HTTPException(status_code=422, detail="Choose a .zip project archive.")
            archive = await project_zip.read(_MAX_PROJECT_ARCHIVE_BYTES + 1)
            await project_zip.close()
            meta = _store_project_archive(archive, project_zip.filename)
            project_id = str(meta["project_id"])
            project = _PROJECTS[project_id]
            source_root = _project_source_root(project)
            available_sources.append("code")
            project_connection = {
                "type": "zip",
                "github_url": None,
                "project_id": project_id,
                "project_name": meta["project_name"],
                "file_count": meta["file_count"],
            }
        elif project_id:
            project = _PROJECTS.get(project_id)
            if project is None:
                raise HTTPException(
                    status_code=422,
                    detail="Upload a project ZIP before enabling source-code context.",
                )
            source_root = _project_source_root(project)
            available_sources.append("code")
            project_connection = {
                "type": "zip",
                "github_url": None,
                "project_id": project_id,
                "project_name": None,
                "file_count": None,
            }
        elif github_url:
            project_connection = {
                "type": "github",
                "github_url": github_url,
                "project_id": None,
                "project_name": github_url.rstrip("/").split("/")[-1] or None,
                "file_count": None,
            }

        db_info = str(form.get("db_info") or "").strip()
        api_network_logs = str(form.get("api_network_logs") or "").strip()
        other_notes = str(form.get("other_notes") or "").strip()
        incident_description = str(form.get("incident_description") or "").strip()
        functionality_failed = str(form.get("functionality_failed") or "").strip()
        expected_behavior = str(form.get("expected_behavior") or "").strip()
        actual_behavior = str(form.get("actual_behavior") or "").strip()
        environment = str(form.get("environment") or "").strip()
        time_window_start = str(form.get("time_window_start") or "").strip()
        time_window_end = str(form.get("time_window_end") or "").strip()
        reproduction_steps = str(form.get("reproduction_steps") or "").strip()
        use_ai = str(form.get("use_ai") or "").lower() in {"1", "true", "yes", "on"}
    else:
        payload = await http_request.json()
        try:
            request = InvestigationRequest.model_validate(payload)
        except Exception as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        log_text = request.log_text
        stack_trace_text = request.stack_trace_text
        github_url = request.github_url.strip()
        db_info = request.db_info.strip()
        api_network_logs = request.api_network_logs.strip()
        other_notes = request.other_notes.strip()
        incident_description = request.incident_description
        functionality_failed = request.functionality_failed
        expected_behavior = request.expected_behavior
        actual_behavior = request.actual_behavior
        environment = request.environment
        time_window_start = request.time_window_start
        time_window_end = request.time_window_end
        reproduction_steps = request.reproduction_steps
        use_ai = request.use_ai

        if "code" in request.available_sources or request.project_id:
            project = _PROJECTS.get(request.project_id or "")
            if project is None:
                raise HTTPException(
                    status_code=422,
                    detail="Upload a project ZIP before enabling source-code context.",
                )
            source_root = _project_source_root(project)
            available_sources.append("code")
            project_connection = {
                "type": "zip",
                "github_url": None,
                "project_id": request.project_id,
                "project_name": None,
                "file_count": None,
            }
        elif github_url:
            project_connection = {
                "type": "github",
                "github_url": github_url,
                "project_id": None,
                "project_name": github_url.rstrip("/").split("/")[-1] or None,
                "file_count": None,
            }

    evidence_sources_used = ["application_log"]
    extra_notes: list[str] = []
    if stack_trace_text:
        evidence_sources_used.append("stack_trace")
    if db_info:
        evidence_sources_used.append("database_info")
        extra_notes.append(f"[Database Read-Only Info]\n{db_info}")
    if api_network_logs:
        evidence_sources_used.append("api_network_logs")
        extra_notes.append(f"[API/Network Logs]\n{api_network_logs}")
    if other_notes:
        evidence_sources_used.append("other_notes")
        extra_notes.append(f"[Other/Deployment Notes]\n{other_notes}")
    if "code" in available_sources:
        evidence_sources_used.append("code")

    combined_description = "\n\n".join(
        part for part in [incident_description, *extra_notes] if part
    )

    context: IncidentContext = {
        "summary": None,
        "functionality_failed": functionality_failed or None,
        "expected_behavior": expected_behavior or None,
        "actual_behavior": actual_behavior or None,
        "environment": environment or None,
        "time_window_start": time_window_start or None,
        "time_window_end": time_window_end or None,
        "reproduction_steps": reproduction_steps or None,
    }
    try:
        result = analyze_incident(
            log_text=log_text or None,
            stack_trace_text=stack_trace_text or None,
            log_source_reference="application log",
            stack_trace_source_reference="stack trace",
            incident_description=combined_description or None,
            incident_context=context,
            available_sources=available_sources,
            source_root=source_root,
            supervisor_model=_create_model() if use_ai else None,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    report = dict(result["report"])
    report["project_connection"] = project_connection
    report["evidence_sources_used"] = evidence_sources_used
    confidence = dict(report.get("confidence", {}))
    recommended = [
        src
        for src in confidence.get("recommended_sources", [])
        if src not in evidence_sources_used
    ]
    confidence["recommended_sources"] = recommended
    report["confidence"] = confidence
    return report


app.mount("/", StaticFiles(directory=_STATIC_DIR, html=True), name="frontend")
