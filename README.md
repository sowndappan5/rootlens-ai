
# RootLens AI

<p align="center">
  <img src="docs/images/root-lens.png" alt="RootLens AI Logo" width="280" />
</p>

<p align="center">
  <strong>Evidence-Driven Software Debugging</strong>
</p>

<p align="center">
  An AI-powered debugging assistant that connects logs, source code,
  and stack traces to help developers investigate software failures
  with traceable evidence.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/Generative_AI-LLM-8B5CF6" alt="Generative AI" />
  <img src="https://img.shields.io/badge/License-Apache_2.0-blue" alt="License" />
  <img src="https://img.shields.io/badge/Contributions-Welcome-brightgreen" alt="Contributions Welcome" />
</p>

## Overview

Debugging complex software failures often requires developers to manually inspect logs, trace errors, and connect information across multiple files. Existing AI assistants may suggest solutions without sufficient evidence, making their conclusions difficult to trust.

RootLens AI is an open-source, AI-assisted debugging and root cause investigation platform that combines local evidence analysis with optional Large Language Model (LLM) assistance.

It extracts relevant evidence from approved project files, presents structured investigation reports, and optionally generates hypotheses linked to supporting evidence.

Unlike generic AI debugging assistants, RootLens AI prioritizes evidence traceability, developer control, privacy, and transparent uncertainty.

> RootLens AI is an early-stage prototype. It assists developers in investigating failures rather than guaranteeing verified root causes.

## Features

- **Evidence Extraction:** Analyze application logs, source code, and stack traces.
- **AI-Assisted Investigation:** Generate evidence-linked failure hypotheses using an optional LLM.
- **Evidence Traceability:** Reference supporting evidence and validate AI-generated references.
- **Local-First Analysis:** Process approved project files through a locally running backend.
- **Developer Control:** Review and approve files before analysis.
- **Privacy Safeguards:** Default path exclusions, best-effort redaction, and consent-based external AI processing.
- **Read-Only Investigation:** No execution of project code or modification of project files.
- **Evaluation:** Reproducible benchmarks using synthetic software failure scenarios.

## Tech Stack

- **Backend:** Python, FastAPI, Pydantic
- **Frontend:** React, TypeScript, Vite
- **AI:** Generative AI, LLMs, OpenAI-compatible API
- **Testing:** pytest, synthetic incident benchmarks

## Getting Started

Follow the [setup and contribution guide](CONTRIBUTING.md)
to install dependencies and run RootLens AI locally.

## Contributing

RootLens AI is part of the **Elite Coders Winter of Code** program and welcomes contributors of all skill levels.

Explore practical opportunities in Generative AI, LLMs, Agentic AI, multi-agent systems, MCP, backend development, frontend development, testing, and documentation.

- [Contribution Guidelines](CONTRIBUTING.md)
- [Open Issues](https://github.com/sowndappan5/rootlens-ai/issues)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security Policy](SECURITY.md)

## License

Licensed under the [Apache License 2.0](LICENSE).

---

<p align="center">
  <strong>Evidence first. AI assistance second. Developer verification always.</strong>
</p>
