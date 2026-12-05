# Contributor issue drafts

These drafts are not GitHub issues until explicit authorization is received.

## 1. Add CSV log ingestion
- Problem: CSV telemetry is unsupported.
- Motivation: Many local systems export CSV.
- Requirements: adapter, validation, timestamp and severity mapping.
- Acceptance: unit tests and docs.
- Difficulty: beginner; labels beginner, backend, observability.
- Prerequisite: canonical event schema.
- Out of scope: database storage.

## 2. Improve timestamp validation
- Problem: timezone and epoch formats need clearer diagnostics.
- Requirements: support ISO 8601 and Unix seconds, UTC conversion.
- Acceptance: invalid, naive, aware, and epoch tests.
- Difficulty: beginner; labels beginner, backend, testing.
- Out of scope: time-zone inference.

## 3. Expand severity normalization
- Problem: common severity spellings need aliases.
- Requirements: documented alias table and unknown handling.
- Acceptance: tests for uppercase, lowercase, numeric levels, and unknown.
- Difficulty: beginner; labels beginner, backend.

## 4. Frontend accessibility
- Problem: controls need labels and keyboard behavior.
- Acceptance: semantic labels, focus states, status announcements.
- Difficulty: beginner; labels beginner, frontend.

## 5. Upload validation tests
- Problem: coverage for empty, binary, oversized, and unsupported uploads.
- Acceptance: API status-code tests and no tracebacks.
- Difficulty: beginner; labels testing, backend.

## 6. API documentation examples
- Problem: OpenAPI lacks runnable request examples.
- Acceptance: endpoint descriptions and example payload.
- Difficulty: beginner; labels documentation, backend.

## 7. Synthetic configuration scenario
- Problem: add a realistic invalid setting propagation scenario.
- Acceptance: deterministic record, ground truth, and evaluation coverage.
- Difficulty: beginner; labels dataset, testing.

## 8. Timeline pagination
- Problem: large timelines remain limited only in UI slicing.
- Acceptance: backend pagination or windowed view.
- Difficulty: beginner/intermediate; labels frontend, backend.

## 9. Add Isolation Forest detector
- Problem: provide a replaceable ML anomaly detector.
- Requirements: implement detector interface; CPU only; reject missing baselines.
- Acceptance: unit and evaluation tests.
- Difficulty: intermediate; labels machine learning, backend.
- Out of scope: GPU training.

## 10. Improve template mining
- Problem: built-in masking misses URLs and tokens.
- Requirements: replacement or Drain3 adapter.
- Acceptance: deduplicate representative records and preserve IDs.
- Difficulty: intermediate; labels machine learning, observability.

## 11. Trace-derived dependency graph
- Problem: derive edges from trace IDs.
- Requirements: infer edges only with sufficient evidence and report uncertainty.
- Acceptance: cycle and disconnected tests.
- Difficulty: intermediate; labels observability, graph.

## 12. Enhanced temporal correlation
- Problem: support configurable windows and delayed propagation.
- Requirements: trace-aware windows and score explanations.
- Acceptance: clock-skew fixtures.
- Difficulty: intermediate; labels backend, observability.

## 13. Evidence contradiction detection
- Problem: candidates need negative evidence.
- Requirements: identify healthy or conflicting groups.
- Acceptance: contradiction fields are traceable.
- Difficulty: intermediate; labels ranking, testing.

## 14. Timeline visualization
- Problem: the frontend needs service and severity timeline views.
- Acceptance: responsive visualization and expandable details.
- Difficulty: intermediate; labels frontend.

## 15. OpenTelemetry log adapter
- Problem: OTLP/OTel JSON should normalize into canonical events.
- Requirements: resource, attributes, trace context, and timestamp mapping.
- Acceptance: fixture tests and schema docs.
- Difficulty: intermediate; labels observability, backend.

## 16. Benchmark baseline runners
- Problem: earliest, frequent, severity, and anomaly baselines are not fully runnable.
- Acceptance: reproducible metrics and failure cases.
- Difficulty: intermediate; labels testing, benchmarking.

## 17. Graph-based ranking
- Problem: add propagation-aware graph ranking.
- Requirements: configurable direction and weighting.
- Acceptance: DAG, cycle, and disconnected tests.
- Difficulty: advanced; labels graph, machine learning.

## 18. Multi-signal correlation
- Problem: combine logs, traces, and metrics.
- Requirements: clear interfaces and abstention.
- Acceptance: time-aligned fixture tests.
- Difficulty: advanced; labels observability, research.

## 19. Uncertainty-aware ranking
- Problem: current scores lack calibration and abstention confidence.
- Requirements: calibrated or qualitative uncertainty model.
- Acceptance: evaluation split and calibration report.
- Difficulty: advanced; labels research, machine learning.

## 20. Agentic verification prototype
- Problem: demonstrate bounded evidence retrieval.
- Requirements: read-only tools, budgets, contradictions, stop conditions.
- Acceptance: grounded report and failure tests.
- Difficulty: advanced; labels agentic-ai, security.
