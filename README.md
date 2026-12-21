
# RootLens AI

<p align="center">
  <img src="docs/images/root-lens.png" alt="RootLens AI Logo" width="280" />
</p>

<p align="center">
  <strong>Evidence-Driven Software Debugging</strong>
</p>

<p align="center">
  An AI-powered investigation system that connects evidence across logs,
  source code, databases, and networks to help developers find likely causes
  of software failures.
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

When a failure appears during development, testing, or in production, its cause may span application code, logs, database activity, network behavior, and other parts of the system. Developers often have to inspect these sources separately and piece together what happened. AI assistants can speed up that work, but their conclusions are not guaranteed and may be difficult to verify without supporting evidence.

RootLens AI is an open-source debugging project with a vision for a multi-agent root cause investigation system. It aims to trace failures across relevant system evidence—including logs, source code, database activity and results, network logs, and stack traces—and explain likely causes with links to the evidence behind the analysis.

The investigation should follow the evidence wherever it leads, checking additional sources when needed. RootLens AI is intended to present evidence-backed findings and uncertainty, rather than treating an AI-generated hypothesis as a guaranteed root cause.

RootLens AI prioritizes evidence traceability, developer control, privacy, and transparent uncertainty. Analysis is designed to be read-only: it should inspect approved evidence without executing project code or modifying project files.

> RootLens AI is an early-stage prototype. The broader vision includes investigating evidence across code, databases, networks, and other system components; current prototype capabilities may be more limited. Its findings are investigative leads, not guaranteed or independently verified root causes.

## Project Goals

- **Cross-System Investigation:** Connect relevant evidence from logs, source code, stack traces, database activity and results, network logs, and other available sources.
- **Failure Analysis Across Environments:** Help investigate failures encountered in development, testing, and production.
- **Multi-Agent Analysis:** Coordinate AI-assisted investigation of different evidence and connect the findings.
- **Evidence-Linked Findings:** Show which evidence supports a proposed cause and make uncertainty clear.
- **Developer Control and Privacy:** Let developers choose what evidence to analyze, with privacy safeguards and consent for any external AI processing.
- **Read-Only Approach:** Inspect approved evidence without running project code or changing project files.
- **Evaluation:** Use reproducible benchmarks based on synthetic software failure scenarios.

## Current Prototype

The current prototype focuses on extracting evidence from approved project files, especially application logs, source code, and stack traces. It can optionally use an LLM to generate hypotheses linked to supporting evidence. Broader investigation across databases, networks, and other system components is part of the project vision and may not yet be implemented.

See [Project Vision and Current State](project-vision.md) for the intended workflow and current gaps, and [RootLens AI Milestones](../milestones.md/milestones.md) for the staged roadmap.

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
