# Limitations

- The current evaluator is synthetic and cannot demonstrate production effectiveness.
- The candidate classifier uses keyword patterns and may misclassify novel logs.
- Temporal midpoint anomaly detection can be distorted by boundary selection.
- No metrics or distributed traces are ingested.
- Dependency edges are manually configured.
- Reports are not persistent.
- Authentication and authorization are absent.
- Redaction is not yet implemented beyond untrusted-input handling.
- LLM grounding, causal inference, and production integrations are future work.
