# Maintainer guide

## Development workflow

Keep core engine changes independent of HTTP and UI code. Run unit, integration, evaluation, lint, and frontend build checks. Document new assumptions and limitations.

## Algorithm changes

Update `docs/algorithms.md`, factor weights, tests, and benchmark results. Never tune against the same scenarios used for held-out claims.

## Releases

Verify license approval, dependency licenses, generated data, no secret files, test results, and benchmark reproduction. Create release notes from actual changes.

## Issue triage

Use labels for difficulty, subsystem, type, and research area. Reproduce backend defects with the smallest telemetry fixture. Label requirements that need maintainer decisions.
