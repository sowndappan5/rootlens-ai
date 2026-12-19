import json

import pytest
from fastapi.testclient import TestClient

from rootlens.api.app import app
from rootlens.project_analysis import (
    EvidenceItem,
    ExternalProviderError,
    LLMAnalysis,
    LLMConfig,
    ProjectAnalysisRequest,
    _call_openai_compatible,
    analyze_project,
)

client = TestClient(app)

PROJECT_FILES = [
    {
        "path": "demo/logs/application.json",
        "content": json.dumps([
            {
                "event_id": "db-error-1",
                "timestamp": "2026-01-01T00:00:00Z",
                "service_name": "orders",
                "severity": "ERROR",
                "message": "database password=do-not-send connection refused alice@example.com",
            }
        ]),
    },
    {
        "path": "demo/errors/traceback.txt",
        "content": (
            'Traceback (most recent call last):\n'
            '  File "demo/src/app.py", line 3, in handle\n'
            'RuntimeError: upstream call failed\n'
        ),
    },
    {
        "path": "demo/src/app.py",
        "content": "def handle():\n    connect()\n    raise RuntimeError('failed')\n",
    },
]


def test_project_analysis_correlates_logs_traceback_and_source_locally():
    response = client.post(
        "/api/v1/project/analyze",
        json={"files": PROJECT_FILES, "allow_external_model": False},
    )
    assert response.status_code == 200
    report = response.json()
    assert report["mode"] == "local_evidence"
    assert report["log_events_found"] == 1
    assert report["trace_references_found"] == 1
    assert any(item["path"] == "demo/src/app.py" for item in report["evidence"])
    assert all("do-not-send" not in item["excerpt"] for item in report["evidence"])
    assert all("alice@example.com" not in item["excerpt"] for item in report["evidence"])
    assert report["redaction_counts"]["credential_assignment"] == 1
    assert report["likely_causes"] == []


def test_project_analysis_keeps_unstructured_error_logs_and_project_context():
    response = client.post(
        "/api/v1/project/analyze",
        json={
            "files": [
                {"path": "demo/logs/server.log", "content": "ERROR database connection refused\nINFO retrying\n"},
                {"path": "demo/README.md", "content": "# Demo service\nRuns the orders API.\n"},
            ],
            "allow_external_model": False,
        },
    )
    assert response.status_code == 200
    evidence = response.json()["evidence"]
    assert any(item["kind"] == "log" and "connection refused" in item["excerpt"] for item in evidence)
    assert any(item["kind"] == "project_context" for item in evidence)


def test_project_analysis_external_mode_requires_complete_provider_configuration(monkeypatch):
    monkeypatch.delenv("ROOTLENS_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("ROOTLENS_LLM_MODEL", raising=False)
    monkeypatch.delenv("ROOTLENS_LLM_API_KEY", raising=False)
    response = client.post(
        "/api/v1/project/analyze",
        json={"files": PROJECT_FILES, "allow_external_model": True},
    )
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()


def test_llm_status_never_returns_the_configured_api_key(monkeypatch):
    monkeypatch.setenv("ROOTLENS_LLM_BASE_URL", "https://provider.example/v1")
    monkeypatch.setenv("ROOTLENS_LLM_MODEL", "test-model")
    monkeypatch.setenv("ROOTLENS_LLM_API_KEY", "do-not-return-this-key")
    response = client.get("/api/v1/project/llm-status")
    assert response.status_code == 200
    assert response.json() == {"configured": True}
    assert "do-not-return-this-key" not in response.text


def test_configured_provider_is_not_called_without_explicit_consent(monkeypatch):
    monkeypatch.setenv("ROOTLENS_LLM_BASE_URL", "https://provider.example/v1")
    monkeypatch.setenv("ROOTLENS_LLM_MODEL", "test-model")
    monkeypatch.setenv("ROOTLENS_LLM_API_KEY", "test-key")

    def forbidden_call(*_args):
        raise AssertionError("Provider called without explicit consent")

    monkeypatch.setattr("rootlens.project_analysis._call_openai_compatible", forbidden_call)
    response = client.post(
        "/api/v1/project/analyze",
        json={"files": PROJECT_FILES, "allow_external_model": False},
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "local_evidence"


def test_project_analysis_sends_only_sanitized_evidence_and_checks_llm_citations(monkeypatch):
    monkeypatch.setenv("ROOTLENS_LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("ROOTLENS_LLM_MODEL", "test-model")
    monkeypatch.setenv("ROOTLENS_LLM_API_KEY", "never-echo-this-key")
    captured = {}

    def fake_llm(config, evidence):
        captured["evidence"] = [item.excerpt for item in evidence]
        evidence_id = next(item.evidence_id for item in evidence if item.kind == "log")
        return LLMAnalysis(
            summary="A request failed.",
            what_happened="The service could not connect to its dependency.",
            where=[next(item.evidence_id for item in evidence if item.path == "demo/src/app.py")],
            likely_causes=[{
                "title": "Dependency connection failure",
                "explanation": "The log reports a refused connection.",
                "likelihood": "medium",
                "evidence_ids": [evidence_id],
                "suggested_fixes": ["Check the dependency endpoint and service health."],
            }],
            missing_evidence=[],
        )

    monkeypatch.setattr("rootlens.project_analysis._call_openai_compatible", fake_llm)
    response = client.post(
        "/api/v1/project/analyze",
        json={"files": PROJECT_FILES, "allow_external_model": True},
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "external_llm"
    assert all("do-not-send" not in excerpt for excerpt in captured["evidence"])
    assert all("alice@example.com" not in excerpt for excerpt in captured["evidence"])


def test_project_analysis_rejects_unprovided_llm_evidence_reference(monkeypatch):
    monkeypatch.setenv("ROOTLENS_LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("ROOTLENS_LLM_MODEL", "test-model")
    monkeypatch.setenv("ROOTLENS_LLM_API_KEY", "never-echo-this-key")

    def fake_llm(_config, _evidence):
        return LLMAnalysis(
            summary="A claim.",
            what_happened="Something failed.",
            where=[],
            likely_causes=[{
                "title": "Unsupported claim",
                "explanation": "No evidence was supplied for this citation.",
                "likelihood": "high",
                "evidence_ids": ["invented-evidence-id"],
                "suggested_fixes": [],
            }],
            missing_evidence=[],
        )

    monkeypatch.setattr("rootlens.project_analysis._call_openai_compatible", fake_llm)
    with pytest.raises(ExternalProviderError, match="evidence"):
        analyze_project(ProjectAnalysisRequest(files=PROJECT_FILES, allow_external_model=True))


def test_openai_compatible_request_contains_sanitized_evidence_and_uses_bounded_configuration(monkeypatch):
    captured = {}
    analysis = {
        "summary": "Request failed.",
        "what_happened": "The service could not reach its dependency.",
        "where": ["E0001"],
        "likely_causes": [{
            "title": "Connection failure",
            "explanation": "A log entry reports a refused connection.",
            "likelihood": "medium",
            "evidence_ids": ["E0001"],
            "suggested_fixes": ["Check dependency availability."],
        }],
        "missing_evidence": [],
    }

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self, _limit):
            return json.dumps({
                "choices": [{"message": {"content": json.dumps(analysis)}}]
            }).encode()

    class FakeOpener:
        def open(self, request, timeout):
            captured["url"] = request.full_url
            captured["authorization"] = request.get_header("Authorization")
            captured["body"] = json.loads(request.data)
            captured["timeout"] = timeout
            return FakeResponse()

    monkeypatch.setattr("rootlens.project_analysis.urllib.request.build_opener", lambda *_handlers: FakeOpener())
    report = _call_openai_compatible(
        LLMConfig("https://provider.example/v1", "test-model", "provider-key"),
        [EvidenceItem(
            evidence_id="E0001",
            path="demo/logs/application.json",
            line=None,
            kind="log",
            excerpt='password=<REDACTED:credential> connection refused File "C:/Users/alice/project/app.py", line 3',
        )],
    )

    assert report.summary == "Request failed."
    assert captured["url"] == "https://provider.example/v1/chat/completions"
    assert captured["authorization"] == "Bearer provider-key"
    assert captured["timeout"] == 30
    serialized_body = json.dumps(captured["body"])
    assert "password=<REDACTED:credential>" in serialized_body
    assert "C:/Users/alice" not in serialized_body
    assert "alice" not in serialized_body
    assert "provider-key" not in serialized_body
    assert "demo/logs/application.json" not in serialized_body


def test_project_analysis_rejects_untrusted_browser_origins():
    response = client.post(
        "/api/v1/project/analyze",
        headers={"Origin": "https://untrusted.example"},
        json={"files": PROJECT_FILES, "allow_external_model": False},
    )
    assert response.status_code == 403
