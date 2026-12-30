# RootLens AI

<p align="center">
  <img src="root_lens.png" alt="RootLens AI logo" width="280" />
</p>

<p align="center">
  <strong>Evidence-Driven Software Incident Investigation</strong>
</p>

<p align="center">
  A Python prototype that connects log and stack-trace evidence, checks
  approved source code, and produces an evidence-linked investigation report.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.14+-3776AB?logo=python&logoColor=white" alt="Python 3.14+" />
  <img src="https://img.shields.io/badge/LangGraph-orchestration-6B46C1" alt="LangGraph" />
  <img src="https://img.shields.io/badge/LangChain-models-1C3C3C" alt="LangChain" />
  <img src="https://img.shields.io/badge/Prototype-early_stage-orange" alt="Early-stage prototype" />
  <img src="https://img.shields.io/badge/License-Apache_2.0-blue" alt="Apache 2.0 license" />
</p>

## Overview

RootLens AI is an early-stage, evidence-driven debugging prototype. It
extracts error lines and Python traceback details, preserves where each
observation came from, correlates records that share request or trace IDs,
and can inspect a bounded excerpt from explicitly approved local source code.

An optional LangChain model can choose the next investigation step, propose
evidence-cited hypotheses, and assess those hypotheses against the supplied
evidence. The report keeps observations, hypotheses, AI assessments, and
evidence gaps separate. An AI assessment marked `supported` is not proof of
causation or a guaranteed root cause.

RootLens is designed to inspect approved evidence without executing the
investigated project or changing its files. Review the data-handling notes
below before enabling an external model.

## Project Goals

- **Evidence-led investigation:** Keep findings linked to source references
  and locations.
- **Small, focused agents:** Use deterministic Python for parsing,
  correlation, code excerpt retrieval, and report assembly; use AI only for
  bounded planning and reasoning.
- **Transparent uncertainty:** Separate observed facts, hypotheses,
  assessments, and missing evidence.
- **Developer control and privacy:** Inspect only supplied or approved
  evidence and make external model processing explicit.
- **Read-only investigation:** Do not execute the target project or alter its
  code, logs, database, or infrastructure.
- **Incremental development:** Add external evidence connectors only after
  their access and read-only scope are defined.

## Current Prototype

The current local workflow can:

- Find log lines marked `ERROR`, `FATAL`, or `CRITICAL`.
- Parse Python exception details and traceback frames.
- Create source-linked evidence records and correlate shared request/trace
  identifiers. It does not treat timestamps alone as proof of a relationship.
- Read a small code excerpt for a traceback frame within an approved local
  source root.
- Optionally use a configured LangChain chat model for the supervisor,
  hypothesis generation, and hypothesis assessment.
- Build a deterministic report separating observations, hypotheses,
  assessments, and evidence gaps.

Database, network, and MCP connectors are not implemented. A request to
inspect one of those sources does not access it. The command-line entry point
currently runs the deterministic log analyzer; the full investigation graph
is called through the Python API shown below.

## Tech Stack

- **Language:** Python 3.14+
- **Orchestration:** LangGraph
- **Model integration:** LangChain and `langchain-openai` (OpenAI-compatible
  providers, including the configured Groq-compatible endpoint)
- **Local web app:** FastAPI and Uvicorn
- **Dependencies and environment:** `uv`
- **Tests:** Python `unittest`

## Getting Started

Install dependencies from the repository root:

```powershell
uv sync
```

Run the tests:

```powershell
uv run python -m unittest discover -s tests -v
```

Run the standalone deterministic log analyzer:

```powershell
uv run python main.py
uv run python main.py "samples/incidents/application logs/no_err.log"
```

## Use the Local Web App

Start the app from the repository root:

```powershell
uv run uvicorn rootlens_ai.web:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` and complete the first-run setup: choose an
environment, select evidence sources, and optionally upload a project ZIP
(20 MB maximum). Uploaded project files are extracted into temporary local
storage for read-only source context until the server process stops; they are
not executed. GitHub, database, network-log, and deployment-history
integrations are not available yet and are shown as disconnected. You can
still start an investigation using pasted logs and stack traces.

The default run is deterministic and stays local. To use the configured
external model, set `GROQ_API_KEY` (or `ROOTLENS_AI_API_KEY`) in the server
environment and explicitly check **Use external AI for investigation**.
The optional model also accepts `ROOTLENS_AI_BASE_URL` and `ROOTLENS_AI_MODEL`.
The app is intended for local use and has no authentication; do not expose it
to a network. Do not paste secrets or private incident data unless approved
for that provider.

The UI uses `GET /api/health` and `POST /api/investigations`. The POST accepts
the form fields as JSON and returns the structured investigation report.

## Run an Investigation

The full graph accepts log text, an optional Python traceback, and an
optional chat model. Set `GROQ_API_KEY` in your environment before using the
example model configuration. Do not put keys in source files or incident
payloads.

```python
import os
from pathlib import Path
from pprint import pprint

from langchain_openai import ChatOpenAI
from rootlens_ai.investigation_graph import analyze_incident

llm = ChatOpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
    model="openai/gpt-oss-20b",
)

result = analyze_incident(
    log_text=log_text,
    log_source_reference="application.log",
    stack_trace_text=traceback_text,
    stack_trace_source_reference="incident traceback",
    available_sources=["code"],
    source_root=Path(r"D:\projects\my-app"),
    supervisor_model=llm,
)

pprint(result["report"])
```

The traceback file path must resolve inside `source_root` for Code Context to
read it. `available_sources=["code"]` allows the supervisor to choose code
inspection; it does not force that choice. Without a `supervisor_model`, the
graph runs deterministic analysis and reporting only.

### LangGraph Flow

```mermaid
flowchart TD
  A[Incident Input] --> B[Log Analyzer<br/>Deterministic]
  A --> C[Stack-Trace Analyzer<br/>Deterministic]
  B --> D[Evidence Builder<br/>Deterministic]
  C --> D
  D --> E[Evidence Correlation<br/>Deterministic]
  E --> F[Supervisor<br/>AI, optional]
  F -. Code selected .-> G[Code Context<br/>Deterministic, approved root]
  G --> H[Add Code Evidence]
  H --> E
  F -. Database or network selected .-> I[Source Request Only<br/>Connector not implemented]
  F -. Hypothesis selected .-> J[Hypothesis Generation<br/>AI]
  J --> K[Hypothesis Assessment<br/>AI with citation validation]
  F -. Ask for input or stop .-> L[Finish]
  I --> M[Deterministic Report]
  K --> M
  L --> M
```

To print the Mermaid source for the configured graph:

```python
from pathlib import Path
from rootlens_ai.investigation_graph import get_investigation_graph_mermaid

print(get_investigation_graph_mermaid(llm, source_root=Path.cwd()))
```

Paste the printed Mermaid text into a Mermaid viewer to render it. Building
the graph does not call the model; running an investigation with `llm` does.

### Evidence and Model Data

Log and traceback text is treated as untrusted input. When the supervisor,
hypothesis generator, or verifier is enabled, the corresponding evidence is
sent to the configured model provider. Use only a provider approved for that
data, and sanitize private, customer, or secret values before analysis.

## Contributing

RootLens AI welcomes focused contributions. See
[CONTRIBUTING.md](CONTRIBUTING.md) for setup, testing, and contribution
guidelines.

- [Open Issues](https://github.com/sowndappan5/rootlens-ai/issues)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security Policy](SECURITY.md)

## License

RootLens AI is licensed under the [Apache License 2.0](LICENSE).

---

<p align="center">
  <strong>Evidence first. AI assistance second. Developer verification always.</strong>
</p>
