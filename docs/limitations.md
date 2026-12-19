# Limitations

- The current evaluator is synthetic and cannot demonstrate production effectiveness.
- Cause labels use a narrow phrase allowlist and intentionally leave unseen text unclassified.
- Fixed bins remain sensitive to interval width, time gaps, sparse/short uploads, and time-shifted event distributions.
- The current synthetic holdout shares the generator topology and timing model; it is not external validation.
- The most-frequent baseline can match service localization on the synthetic suite; no improvement claim is supported.
- No metrics or distributed trace spans are ingested; stack-trace text is supported in selected files.
- Folder selection requires browser directory-upload support; discovery and review are bounded to 20,000 entries and 500 candidates.
- Secret/PII redaction uses known patterns and is not exhaustive or guaranteed anonymization. It can miss secrets and may redact useful values.
- Project analysis sends approved raw contents to the local API; only sanitized, bounded evidence excerpts may be sent externally after explicit consent.
- Source/log/trace correlation is heuristic and can fail when trace paths do not match selected source files or evidence is truncated.
- External model behavior is provider-dependent and was tested with mocked responses only; output remains a hypothesis, not verified causality.
- Dependency edges are manually configured.
- Reports are not persistent.
- Authentication and authorization are absent.
- Content sanitization is implemented for common patterns, but operators must review sensitive data and must not treat redaction as complete.
- Evidence IDs are preserved, but there is no independent semantic claim verifier yet.
- Independent semantic claim verification, causal inference, and production integrations are future work.
