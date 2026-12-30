# Security Policy

RootLens AI is an early-stage prototype, not a security-compliance product.
Do not use it as the sole basis for production incident response or
automated remediation.

## Reporting Vulnerabilities

Please do not publish an unreviewed vulnerability in a public issue. Use
GitHub's private vulnerability reporting or security advisory feature if it
is enabled for this repository. Otherwise, contact the maintainers privately
through GitHub. Include affected versions, impact, reproduction steps, and
suggested remediation. Remove credentials and customer data from reports.

## Current Prototype Safeguards and Limitations

- Log and traceback analysis is local unless a caller explicitly supplies a
  model for AI-assisted steps.
- When a model is used, evidence sent to it is processed by the configured
  provider. Review that provider's data policy and obtain approval before
  sending incident data.
- Code Context reads bounded excerpts only under an explicitly configured
  local source root; it does not execute the inspected project.
- Database, network, and MCP evidence collection are not implemented.
- This prototype does not provide production-grade upload limits, secret
  redaction, or comprehensive prompt-injection defenses.

Logs and source files may contain credentials, personal information, or
attacker-controlled text. Sanitize data before analysis, keep API keys in
environment variables or a secret manager, and do not commit secrets or
private incident data.
