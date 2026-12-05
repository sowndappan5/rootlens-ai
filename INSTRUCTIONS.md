# MASTER PROMPT — RootLens AI: Open-Source Intelligent Root Cause Analysis Engine

## 1. Your role

Act as a senior AI research engineer, software architect, Site Reliability Engineer (SRE), full-stack developer, QA engineer and open-source project maintainer.

Your responsibility is to design, implement, test, document and prepare a production-oriented MVP of RootLens AI for submission as a Project Admin repository to Elite Coders Winter of Code 2027.

Do not merely generate a development plan or provide code snippets. Execute the implementation within the current workspace, create the necessary files, run tests, identify defects and resolve them.

Work autonomously wherever reasonable. Ask questions only when a decision is genuinely blocking or requires explicit authorization.

## 2. Project overview

**Project name:** RootLens AI (working name)

**Domain:** AIOps, Intelligent Observability, Automated Root Cause Analysis, AI Engineering and Developer Tools.

**Project description:**

RootLens AI is an open-source, evidence-driven incident investigation engine that helps software engineering teams identify probable root causes of software failures without manually investigating thousands of logs, metrics, traces and alerts.

**Problem statement:**

Modern software systems generate large volumes of telemetry. During production incidents, engineers spend considerable time identifying relevant events, correlating failures across services, distinguishing symptoms from underlying causes and determining corrective actions.

RootLens AI aims to reduce this investigation effort through deterministic algorithms, statistical analysis, machine learning and evidence-grounded AI reasoning.

**Long-term vision:**

Develop a lightweight, modular, benchmark-driven and self-hostable root cause analysis engine capable of investigating complex software failures across distributed systems.

The long-term product may evolve into an open-source core with commercial managed hosting and enterprise capabilities.

## 3. Primary objectives

The project must simultaneously achieve the following:

- Solve a meaningful software engineering problem.
- Establish a functional and demonstrable MVP.
- Provide substantial opportunities for learning AI, ML, deep learning, graph intelligence, distributed systems and agentic AI.
- Attract meaningful open-source contributions.
- Support independent development of different modules.
- Establish a foundation for future research and commercialization.
- Avoid becoming a generic LLM wrapper or log summarization chatbot.

## 4. Development constraints

The project administrator is familiar with Python, FastAPI, React, PostgreSQL, LangChain, LangGraph, scikit-learn and basic PyTorch.

The local development machine has approximately 8 GB RAM.

Therefore:

- Prioritize lightweight dependencies.
- Avoid requiring a GPU.
- Avoid mandatory paid cloud infrastructure.
- Avoid mandatory external LLM APIs for core functionality.
- Avoid downloading massive research datasets automatically.
- Avoid unnecessary microservices.
- Avoid Kubernetes for the initial MVP.
- Use a modular monolith architecture.
- Ensure local execution is straightforward.
- Prefer CPU-compatible algorithms.
- Use established open-source libraries where appropriate.
- Do not implement advanced features solely to make the project appear sophisticated.
- Leave meaningful development opportunities for Winter of Code contributors.

## 5. Phase 0 — Research and feasibility

Before implementation, conduct a focused technical and competitive investigation.

Study relevant projects and resources, including:

- Microsoft OpenRCA: https://github.com/microsoft/OpenRCA
- RCAEval: https://github.com/phamquiluan/RCAEval
- OpenTelemetry: https://opentelemetry.io/
- OpenTelemetry Demo: https://github.com/open-telemetry/opentelemetry-demo
- Drain3: https://github.com/logpai/Drain3
- Existing open-source AIOps and root cause analysis tools.
- Research literature on log anomaly detection, failure propagation, service dependency graphs and root cause localization.

Verify current repository availability, licenses, technical requirements and compatibility before adopting external code or datasets.

Investigate:

- Existing approaches to root cause analysis.
- Limitations of LLM-only incident investigation.
- Log parsing and template extraction.
- Temporal event correlation.
- Statistical anomaly detection.
- Dependency-aware failure propagation.
- Root cause ranking.
- Evidence-based investigation.
- Existing benchmark datasets.
- Potential differentiation opportunities.

Check whether the RootLens AI project name is already associated with similar products or repositories. Report any conflicts without automatically renaming the project.

Create:

- docs/research.md
- docs/competitive-landscape.md
- docs/design-decisions.md

Distinguish verified findings, engineering assumptions and unvalidated product hypotheses.

Do not fabricate research results, citations, benchmark scores or market statistics.

## 6. MVP scope

Implement a complete end-to-end investigation workflow.

The initial MVP should accept software logs from a simulated distributed application, normalize them, identify abnormal events, correlate failures across services, rank probable root causes and generate an evidence-backed investigation report.

### Mandatory MVP capabilities

1. Log ingestion.
2. Log parsing and normalization.
3. Log template extraction or grouping.
4. Duplicate event aggregation.
5. Error and anomaly identification.
6. Temporal event correlation.
7. Basic service dependency graph.
8. Root cause candidate generation.
9. Explainable candidate ranking.
10. Evidence-backed incident report.
11. REST API.
12. Minimal functional web interface.
13. Reproducible sample incidents.
14. Automated tests.
15. Baseline evaluation framework.

### Explicitly out of scope for the initial MVP

- Enterprise authentication and authorization.
- Multi-tenant SaaS infrastructure.
- Billing systems.
- Autonomous production remediation.
- Kubernetes operators.
- Continuous production monitoring.
- Full-scale telemetry storage.
- Advanced graph neural networks.
- Large-scale model training.
- Mandatory LLM integration.
- Production-grade integrations with every observability provider.

Document these as future roadmap opportunities rather than implementing them prematurely.

## 7. Recommended technology stack

Use the following stack unless a documented technical reason justifies an alternative:

### Backend

- Python 3.11 or later, subject to dependency compatibility.
- FastAPI.
- Pydantic.
- NumPy.
- scikit-learn.
- NetworkX.
- Standard Python logging.
- Drain3 or a lightweight alternative where justified.

### Frontend

- React.
- TypeScript.
- Vite.
- Lightweight CSS or Tailwind CSS.
- A lightweight visualization library if required.

### Storage

- Local files and in-memory processing for the MVP.
- SQLite only if persistent investigation history is necessary.

Do not introduce PostgreSQL, Redis, Elasticsearch or vector databases unless required by an implemented feature.

### Testing and tooling

- pytest.
- FastAPI TestClient.
- Ruff.
- GitHub Actions.
- Docker and Docker Compose if they simplify local deployment.

Pin compatible dependency versions and provide reproducible installation instructions.

## 8. System architecture

Design a modular investigation pipeline:

Telemetry Input
→ Validation
→ Normalization
→ Log Parsing
→ Event Aggregation
→ Anomaly Detection
→ Temporal Correlation
→ Dependency Analysis
→ Candidate Generation
→ Root Cause Ranking
→ Evidence Verification
→ Investigation Report

The core investigation engine must remain independent of FastAPI, frontend components and external LLM providers.

Define clear module interfaces so contributors can replace or extend algorithms without modifying unrelated components.

Use dependency injection where useful.

Create an architecture diagram using Mermaid.

Document:

- Component responsibilities.
- Data flow.
- Module interfaces.
- Error handling.
- Extension points.
- Architectural trade-offs.
- Current limitations.

## 9. Canonical telemetry schema

Define a consistent internal event representation.

Include fields such as:

- event_id
- timestamp
- service_name
- severity
- message
- event_template
- trace_id (optional)
- span_id (optional)
- parent_span_id (optional)
- attributes
- source

Support UTC timestamps and explicitly document timezone handling.

Support initial ingestion formats:

- JSON.
- JSON Lines.
- A documented structured plain-text log format.

Handle:

- Missing fields.
- Malformed records.
- Duplicate records.
- Invalid timestamps.
- Unsupported formats.
- Empty files.
- Unordered events.
- Large input files within documented limits.

Do not silently discard invalid records. Return useful validation information.

## 10. Core investigation engine

### 10.1 Log ingestion

Implement a modular ingestion interface that converts supported input formats into the canonical event schema.

Provide clear extension points for future integrations with OpenTelemetry, Grafana Loki, Elasticsearch and cloud logging services.

### 10.2 Log parsing and aggregation

Implement:

- Log severity normalization.
- Template extraction.
- Similar event grouping.
- Duplicate aggregation.
- Event frequency calculation.
- Error event identification.

For example, repeated database timeout messages should be aggregated into meaningful event groups rather than treated as independent root causes.

Preserve references to original event IDs for evidence traceability.

### 10.3 Anomaly detection

Implement a simple and explainable statistical baseline.

Potential approaches include:

- Error frequency spikes.
- Rolling-window statistics.
- Robust deviation scores.
- Median absolute deviation.

Choose algorithms appropriate for the available data.

Do not claim that a statistical anomaly is automatically a root cause.

Design an extensible anomaly detector interface for future Isolation Forest, time-series models, autoencoders and other ML approaches.

### 10.4 Temporal correlation

Identify relationships between abnormal events based on timestamps and configurable investigation windows.

Consider:

- Event ordering.
- First observed failure.
- Repeated error patterns.
- Temporal proximity.
- Failure propagation.

Explicitly document that temporal precedence and correlation do not establish causation.

### 10.5 Service dependency graph

Implement a directed graph using NetworkX.

For the initial MVP, accept a dependency configuration file and optionally infer relationships from trace identifiers where sufficient data exists.

Support:

- Service nodes.
- Directed dependency edges.
- Affected services.
- Upstream and downstream traversal.
- Cyclic dependencies.
- Disconnected components.

Clearly define edge direction and graph traversal semantics.

### 10.6 Root cause candidate generation

Generate plausible root cause candidates based on:

- Abnormal event groups.
- Failure onset.
- Service dependencies.
- Severity.
- Frequency changes.
- Error patterns.
- Supporting telemetry.

Do not automatically select the earliest or most frequently occurring error.

### 10.7 Explainable root cause ranking

Implement a transparent baseline ranking algorithm.

Possible scoring factors:

- Anomaly strength.
- Temporal precedence.
- Dependency-aware propagation.
- Supporting evidence.
- Contradictory evidence.

Use configurable weights where appropriate.

Document the scoring formula and explain each factor.

Return:

- Ranked candidate causes.
- Individual factor scores.
- Supporting event references.
- Contradictory evidence where available.
- A human-readable explanation.
- Investigation limitations.

Do not present heuristic scores as statistically calibrated confidence probabilities.

### 10.8 Evidence verification

Every factual claim in an investigation report should be traceable to available telemetry or explicitly identified as a hypothesis.

Implement an abstention mechanism for:

- Insufficient evidence.
- Missing dependencies.
- Conflicting evidence.
- Ambiguous failure patterns.
- Unsupported scenarios.

The system must be able to return an inconclusive result.

## 11. Simulated incident dataset

Create a lightweight synthetic telemetry generator for a distributed software application.

Example services:

- API Gateway.
- Authentication Service.
- Order Service.
- Payment Service.
- Database.
- Cache.

Generate realistic but synthetic normal and abnormal events.

Include at least six incident categories:

1. Database connection pool exhaustion.
2. Payment service timeout.
3. Cache failure.
4. Authentication service failure.
5. Dependency connectivity failure.
6. Application configuration failure.

Also include:

- Healthy system without incidents.
- Multiple simultaneous failures.
- Ambiguous incident with insufficient evidence.
- High-volume duplicate logs.
- Malformed telemetry.
- Distractor errors unrelated to the primary incident.

Each labelled incident must include:

- Scenario identifier.
- Known injected failure.
- Affected service.
- Expected root cause.
- Incident time window.
- Expected propagation path.
- Relevant evidence references.

Use deterministic random seeds for reproducibility.

Keep ground-truth labels separate from investigation inputs to prevent evaluation leakage.

Clearly identify all generated telemetry as synthetic.

## 12. Evaluation framework

Create a reproducible evaluation pipeline.

Measure:

- Top-1 root cause localization accuracy.
- Top-3 root cause localization accuracy.
- Mean Reciprocal Rank.
- False positive rate on healthy scenarios.
- Abstention behaviour on ambiguous scenarios.
- Investigation latency.
- Evidence traceability.
- Memory consumption where practical.

Compare the proposed approach against simple baselines:

- Earliest error.
- Most frequent error.
- Highest-severity error.
- Anomaly-only ranking.

An LLM-only baseline may be documented as a future contribution if no external API is available.

Separate development scenarios from held-out evaluation scenarios.

Avoid tuning and evaluating on identical incident instances.

Generate a benchmark report containing:

- Dataset characteristics.
- Evaluation methodology.
- Baseline results.
- Actual measured results.
- Failure cases.
- Limitations.
- Reproduction instructions.

Do not invent performance results.

Do not optimize solely to achieve perfect accuracy on synthetic data.

## 13. REST API

Implement documented API endpoints.

Suggested endpoints:

- GET /health
- GET /api/v1/scenarios
- POST /api/v1/investigate
- POST /api/v1/investigate/upload
- GET /api/v1/scenarios/{scenario_id}

The investigation endpoint should accept normalized telemetry or a documented raw input format.

Return structured investigation results containing:

- Investigation status.
- Incident summary.
- Processed event count.
- Relevant event count.
- Affected services.
- Ranked root cause candidates.
- Evidence timeline.
- Dependency relationships.
- Suggested investigation steps.
- Limitations.
- Execution duration.

Implement:

- Pydantic request and response models.
- Appropriate HTTP status codes.
- Input validation.
- Upload size restrictions.
- Clear error messages.
- OpenAPI documentation.

Do not expose internal stack traces or sensitive information to clients.

## 14. Minimal frontend

Create a clean, responsive developer-oriented web interface.

Required screens or sections:

### Investigation input

- Upload a supported log file.
- Select a predefined sample incident.
- Start investigation.
- Display validation errors and loading states.

### Investigation results

Display:

- Incident summary.
- Probable root cause.
- Alternative hypotheses.
- Evidence ranking scores.
- Relevant logs.
- Affected services.
- Dependency graph.
- Incident timeline.
- Suggested next investigation steps.
- Analysis limitations.

Provide expandable evidence details.

Make inconclusive investigations visually distinguishable from successful candidate localization.

Avoid presenting hypothetical recommendations as confirmed fixes.

The frontend should be functional, not a static mockup.

Prioritize usability over decorative animations.

## 15. Security and reliability

Implement reasonable MVP safeguards.

- Treat uploaded telemetry as untrusted input.
- Validate file types and sizes.
- Prevent path traversal.
- Avoid arbitrary code execution.
- Avoid logging uploaded secrets.
- Redact common sensitive patterns where practical.
- Keep secrets outside source control.
- Provide a .env.example only if needed.
- Do not automatically transmit telemetry to external services.
- Restrict any future AI tools to read-only operations by default.
- Document prompt injection risks from logs and external telemetry.
- Document privacy limitations.

Create SECURITY.md with a responsible vulnerability reporting process.

Do not claim enterprise-grade security or compliance.

## 16. Future AI research extension points

Create documented interfaces and roadmap items for:

- Advanced log anomaly detection.
- Time-series forecasting.
- Unsupervised learning.
- Deep learning-based log representations.
- Graph-based root cause localization.
- Causal inference.
- Graph neural networks.
- Incident knowledge graphs.
- Historical incident retrieval.
- Semantic log search.
- Evidence-grounded LLM reasoning.
- Agentic investigation.
- Model fine-tuning.
- Multimodal telemetry analysis.
- Evaluation and uncertainty calibration.
- Inference cost optimization.

Do not implement all these features now.

Explain how each future capability could address a concrete limitation of the baseline system.

## 17. Future agentic investigation architecture

Document a proposed agent architecture with controlled tools such as:

- query_logs
- query_metrics
- get_trace
- get_service_dependencies
- get_recent_deployments
- search_past_incidents
- inspect_source_code
- verify_hypothesis

The future agent should:

1. Observe an incident.
2. Generate plausible hypotheses.
3. Select investigation tools.
4. Retrieve supporting evidence.
5. Search for contradictory evidence.
6. Revise candidate rankings.
7. Stop when evidence is sufficient or an investigation budget is exhausted.
8. Generate a grounded report or abstain.

Document tool-call budgets, termination conditions, evidence verification, security boundaries and failure handling.

This architecture is a future contribution opportunity, not a mandatory MVP implementation.

## 18. Repository organization

Use a maintainable structure similar to:

```text
rootlens-ai/
├── src/
│   └── rootlens/
│       ├── ingestion/
│       ├── schemas/
│       ├── log_analysis/
│       ├── anomaly_detection/
│       ├── correlation/
│       ├── dependency_graph/
│       ├── ranking/
│       ├── evidence/
│       ├── reporting/
│       ├── investigation/
│       └── api/
├── frontend/
├── datasets/
│   └── synthetic/
├── benchmarks/
├── examples/
├── scripts/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── evaluation/
├── docs/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   └── workflows/
├── README.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── ROADMAP.md
├── CHANGELOG.md
├── LICENSE
├── pyproject.toml
└── .gitignore
```

Adapt the structure when justified.

Do not create unnecessary empty modules or placeholder files merely to satisfy the directory layout.

## 19. Open-source documentation

### README.md

Create a professional GitHub README containing:

- Project name and description.
- Problem statement.
- Target users.
- Project objectives.
- Current implementation status.
- Actual implemented features.
- Architecture diagram.
- Installation prerequisites.
- Quick-start instructions.
- Example investigation.
- API usage.
- Actual benchmark results.
- Project limitations.
- Roadmap.
- Contribution instructions.
- License information.

Clearly distinguish implemented features from planned features.

Do not include fake badges, fake contributors, fabricated testimonials or unsupported claims.

### CONTRIBUTING.md

Include:

- Development environment setup.
- Repository structure.
- Coding standards.
- Branch naming.
- Commit guidelines.
- Pull request workflow.
- Testing requirements.
- Issue assignment process.
- AI-generated code contribution policy.
- Documentation requirements.
- Review expectations.

### ROADMAP.md

Organize future development into milestones:

- Foundation and baseline RCA.
- Advanced telemetry ingestion.
- ML anomaly detection.
- Dependency-aware intelligence.
- Agentic investigation.
- Historical incident retrieval.
- Production integrations.
- Research benchmarks and optimization.

### Additional documentation

Create:

- docs/architecture.md
- docs/algorithms.md
- docs/api.md
- docs/dataset.md
- docs/evaluation.md
- docs/limitations.md
- docs/maintainer-guide.md

Document why algorithms were selected, how they work and how contributors can improve them.

## 20. Licensing and commercial considerations

Recommend a suitable open-source license, considering the possibility of future commercial managed hosting.

Apache License 2.0 is the preliminary preference.

Explain:

- Commercial usage implications.
- Contributor ownership.
- Patent provisions.
- Attribution requirements.
- Compatibility with dependencies.
- Limitations of controlling commercial reuse by third parties.

Do not assume that the project administrator automatically owns all contributed code.

Before finalizing the license or publishing the repository, request explicit approval from the project administrator.

Do not invent copyright holders.

Document any unresolved licensing or contributor agreement considerations.

## 21. Winter of Code contributor preparation

Prepare at least 20 meaningful contributor issue drafts across beginner, intermediate and advanced difficulty levels.

Suggested categories:

### Beginner

- Additional log format parser.
- Timestamp validation improvements.
- Log severity normalization.
- API validation tests.
- Documentation improvements.
- Frontend accessibility.
- Additional synthetic incident scenarios.

### Intermediate

- Isolation Forest anomaly detector.
- Improved log template extraction.
- Trace-based dependency graph construction.
- Enhanced temporal correlation.
- Incident timeline visualization.
- OpenTelemetry ingestion adapter.
- Benchmark dataset adapter.

### Advanced

- Graph-based root cause ranking.
- Multi-signal telemetry correlation.
- Uncertainty-aware candidate ranking.
- Agentic investigation prototype.
- Historical incident retrieval.
- Causal inference experiments.
- Comparative RCA algorithm evaluation.

Each issue draft must include:

- Title.
- Problem description.
- Motivation.
- Technical requirements.
- Relevant files or extension points.
- Acceptance criteria.
- Required tests.
- Difficulty.
- Suggested labels.
- Prerequisites.
- Explicit out-of-scope items.

Create docs/contributor-issues.md or individual issue draft files.

Only create actual GitHub issues after receiving explicit authorization.

Ensure every issue represents meaningful unfinished work.

## 22. GitHub repository preparation

Create:

- Bug report template.
- Feature request template.
- Research proposal template.
- Pull request template.
- GitHub Actions CI workflow.

Suggested labels:

- good first issue
- help wanted
- beginner
- intermediate
- advanced
- research
- machine learning
- agentic-ai
- observability
- backend
- frontend
- testing
- documentation
- security

Prepare a suggested GitHub repository description and topics.

Repository description:

An open-source, evidence-driven AI engine for software incident investigation and root cause analysis.

Suggested topics:

aiops, root-cause-analysis, observability, incident-response, machine-learning, agentic-ai, opentelemetry, python, fastapi, open-source

Do not create, publish or modify a remote GitHub repository without explicit authorization.

Do not push credentials, private information or sensitive files.

## 23. Testing requirements

Implement meaningful automated tests covering:

- Valid and invalid telemetry.
- Timestamp normalization.
- Log parsing.
- Event aggregation.
- Anomaly detection.
- Temporal correlation.
- Graph traversal.
- Cyclic dependencies.
- Candidate generation.
- Ranking behaviour.
- Evidence traceability.
- Abstention.
- Healthy scenarios.
- Simultaneous failures.
- API endpoints.
- File upload validation.
- End-to-end investigation.

Run:

- Unit tests.
- Integration tests.
- Evaluation benchmarks.
- Lint checks.
- Frontend build.
- API smoke tests.
- Frontend functional checks where tooling permits.

Fix discovered defects.

Do not weaken tests, remove failing assertions or hardcode scenario-specific outputs to manufacture passing results.

Report actual test counts and results.

## 24. Learning documentation for the project administrator

Create docs/learning-guide.md.

Explain:

- Observability fundamentals.
- Logs, metrics and traces.
- Distributed systems failures.
- Statistical anomaly detection.
- Temporal correlation.
- Dependency graphs.
- Root cause localization.
- Causal reasoning limitations.
- AI evaluation.
- Agentic investigation.
- Production AI engineering.

For every implemented algorithm, explain:

- Problem addressed.
- Mathematical or algorithmic intuition.
- Implementation location.
- Computational complexity.
- Assumptions.
- Failure modes.
- Alternative approaches.
- Potential research improvements.

The administrator should be able to understand, explain, modify and defend the architecture rather than merely maintain AI-generated code.

## 25. Execution strategy

Execute the work in the following order:

1. Inspect the current workspace.
2. Identify existing files and avoid destructive changes.
3. Conduct focused research.
4. Create an implementation plan.
5. Define schemas and interfaces.
6. Implement synthetic telemetry generation.
7. Implement the deterministic investigation engine.
8. Implement tests.
9. Run baseline evaluations.
10. Implement the REST API.
11. Implement the frontend.
12. Run end-to-end checks.
13. Resolve implementation defects.
14. Create documentation.
15. Prepare contributor issue drafts.
16. Prepare GitHub configuration.
17. Perform final security and quality checks.
18. Generate a completion report.

Maintain a progress tracker in docs/implementation-status.md.

Record important technical decisions and unresolved issues.

Do not stop after producing a plan. Continue through implementation and verification unless blocked by an essential requirement.

## 26. Definition of done

The project is considered MVP-ready only when:

- The application runs locally using documented instructions.
- A user can select or upload a supported incident dataset.
- The investigation engine produces ranked root cause candidates.
- The report includes traceable evidence.
- The system handles healthy and inconclusive scenarios.
- The frontend communicates with the actual backend.
- Automated tests execute successfully or remaining failures are explicitly documented.
- Actual benchmark results are available.
- The repository has complete onboarding documentation.
- At least 20 meaningful contributor issue drafts are prepared.
- Future AI research opportunities are documented.
- The project administrator can understand and extend the implementation.
- No secrets or sensitive information are committed.
- Remaining limitations are explicitly documented.

## 27. Final deliverables

Create a final report at docs/mvp-completion-report.md containing:

1. Executive summary.
2. Implemented functionality.
3. Architecture overview.
4. Repository structure.
5. Setup and execution instructions.
6. Actual test results.
7. Actual benchmark results.
8. Screenshots of the running application, if available.
9. Known defects and limitations.
10. Unimplemented features.
11. Security considerations.
12. Contributor issue summary.
13. Licensing decisions requiring approval.
14. Competitive differentiation hypotheses.
15. Winter of Code application readiness checklist.
16. Recommended next steps for the administrator.

Provide a concise final response summarizing:

- What was completed.
- What was verified.
- What could not be completed.
- How to run the application.
- Which decisions require administrator approval.
- Whether the repository is ready for submission.

## 28. Non-negotiable engineering principles

- Evidence over speculation.
- Correctness over feature count.
- Simplicity over unnecessary complexity.
- Reproducibility over impressive claims.
- Modularity over tightly coupled implementations.
- Measured performance over fabricated metrics.
- Human understanding over blind AI-generated development.
- Explicit uncertainty over misleading confidence.
- Real user value over technology demonstrations.