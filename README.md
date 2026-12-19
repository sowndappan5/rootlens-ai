# RootLens AI

<p align="center">
  <img src="docs/images/root-lens.png" alt="RootLens logo" width="360" />
</p>

## Overview

RootLens AI helps developers investigate software failures in a local project. It collects relevant logs, source code, and error traces, then presents the evidence so developers can understand what may have happened.

The project is an early prototype. Local analysis prepares evidence but does not determine a root cause. An optional external AI can suggest hypotheses only after the user gives separate consent. RootLens is read-only: it does not run project code or change files, databases, or infrastructure.

## Features

- Select a project folder in the web interface and review candidate files before analysis.
- Exclude common generated and sensitive paths by default.
- Analyze approved source files, application logs, and stack traces with bounded local processing.
- Show evidence references, missing context, and redaction counts.
- Optionally request evidence-linked hypotheses from a configured OpenAI-compatible provider.
- Explore synthetic incident scenarios and run the reproducible benchmark.

Secret and personal-data redaction is best-effort pattern matching, not a guarantee. Review files before analysis and do not submit confidential data unless you are authorized to do so.

The benchmark uses small synthetic cases, not production incidents. Its service-ranking baseline also scores 100%; failure-mechanism Top-1 is 4/16 (25%), with 12/16 cases abstaining. These results do not establish production accuracy.

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, Pydantic
- **Frontend:** React, TypeScript, Vite
- **Development and tests:** `uv`, pytest, Ruff, npm
- **Optional AI:** OpenAI-compatible HTTPS chat-completions API; disabled unless configured and separately approved in the interface

LangChain, LangGraph, multi-agent workflows, and MCP are roadmap ideas, not technologies currently used by the application.

## Installation

Install Python 3.11+, [`uv`](https://docs.astral.sh/uv/), Node.js 20+, and npm. Then clone the repository and install dependencies:

```powershell
git clone https://github.com/sowndappan5/rootlens-ai.git
cd rootlens-ai
uv sync --group dev
cd frontend
npm ci
```

## Quick Start

Start the backend from the repository root:

```powershell
uv run uvicorn rootlens.api.app:app --host 127.0.0.1 --port 8000
```

In a second terminal, start the web app:

```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173`, choose a project folder, review the file list, and select **Analyze locally**. File contents are sent to the local API only after you approve the selection and start analysis.

To run checks:

```powershell
uv run pytest -q
uv run ruff check .
```

From `frontend`, run `npm test` and `npm run build`.

## Project Architecture

```mermaid
flowchart LR
    U[Choose folder] --> R[Review and approve files]
    R --> V[Local API validates and sanitizes]
    V --> E[Extract log, trace, and source evidence]
    E --> L[Local evidence report]
    E -->|Separate consent| M[Optional external AI]
    M --> C[Validate evidence references]
    C --> H[Hypotheses for developer review]
```

The browser discovers candidate files; the local API enforces file and request limits, applies best-effort redaction, and extracts bounded evidence. Local mode returns evidence only. External AI receives sanitized excerpts only after explicit consent, and its conclusions are hypotheses—not verified facts.

## Usage Examples

**Local investigation:** Select a project folder, remove files you do not want analyzed, approve the remaining list, and choose **Analyze locally**. A typical result has `mode: "local_evidence"`, an `evidence_ready` or `inconclusive` status, and evidence items with IDs. Local mode returns no root-cause hypotheses.

**Optional AI investigation:** Configure `ROOTLENS_LLM_BASE_URL` (HTTPS), `ROOTLENS_LLM_MODEL`, and `ROOTLENS_LLM_API_KEY` in the backend environment. Then select the external-AI consent option for that analysis. The report may contain hypotheses citing evidence IDs; unsupported citations are rejected. Never commit the API key.

## Roadmap

- **Available now:** project-folder review, privacy safeguards, source/log/trace evidence extraction, and optional consent-gated LLM analysis.
- **Next:** improve evidence verification, uncertainty reporting, and validation of AI-generated hypotheses.
- **Later:** evaluate LangChain/LangGraph, multi-agent investigation, and MCP integrations only after the reporting milestone is validated.
- **Future data sources:** databases, distributed traces, network signals, infrastructure metrics, and deployment history.

## Contributing

We welcome open-source contributions! Start with the project setup above, then read the beginner-friendly [contribution guidelines](CONTRIBUTING.md) for development steps and testing expectations.

## License

Apache-2.0. Copyright 2026 Sowndappan S.
