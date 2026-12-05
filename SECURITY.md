# Security policy

RootLens AI is an MVP, not a security-compliance product.

## Reporting vulnerabilities

Do not publish a vulnerability before it is reviewed. Open a private security advisory on the eventual GitHub repository, or email the maintainer once a public contact is published. Include reproduction steps, impact, affected versions, and suggested remediation.

## MVP safeguards

- Uploads are limited to 5 MB.
- Extensions are checked before processing.
- Uploaded text must be valid UTF-8.
- Raw telemetry is not transmitted externally by the core system.
- API responses avoid stack traces.
- Synthetic telemetry is explicitly labelled.

Telemetry may contain credentials or personal data. Sanitize it before upload and avoid logging sensitive fields. Prompt-injection resistance is required for any future LLM integration.
