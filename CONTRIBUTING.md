# Contributing to RootLens AI

Thank you for your interest in contributing! We welcome contributions from
developers of all experience levels.

## Ways to Contribute

- Report bugs
- Suggest features
- Improve documentation
- Fix existing issues
- Add focused functionality
- Write or improve tests

## Getting Started

1. Fork the repository and clone your fork.
2. Install Python 3.14 or newer and [`uv`](https://docs.astral.sh/uv/).
3. Install dependencies from the repository root:

   ```powershell
   uv sync
   ```

4. Run the tests:

   ```powershell
   uv run python -m unittest discover -s tests -v
   ```

5. To try the deterministic log analyzer:

   ```powershell
   uv run python main.py
   ```

6. To start the local web app:

   ```powershell
   uv run uvicorn rootlens_ai.web:app --host 127.0.0.1 --port 8000
   ```

   Open `http://127.0.0.1:8000`. Deterministic analysis is the default.
   External model use requires server-side provider configuration and explicit
   opt-in in the UI. Never commit API keys.

Database, network, and MCP connectors are not implemented.

## Finding Issues

Check the GitHub Issues section for work labeled **good first issue**,
**help wanted**, **bug**, or **enhancement**. If an issue is unclear, ask
before starting a large change.

## Development Workflow

1. Create a branch for your change.
2. Make a focused change.
3. Add or update tests for behavior changes.
4. Run the test suite:

   ```powershell
   uv run python -m unittest discover -s tests -v
   ```

5. Review the diff, then commit and push your branch.
6. Open a pull request describing the change and test results.

## Coding Guidelines

- Follow the existing Python style and keep changes focused.
- Keep graph state and agent outputs simple, typed, and traceable.
- Prefer deterministic code for parsing, source retrieval, correlation, and
  report formatting. Use AI only when model reasoning is needed.
- Treat logs, tracebacks, and source files as untrusted input.
- Preserve evidence references and distinguish observations, hypotheses, and
  AI assessments.
- A model assessment such as `supported` is not proof of causation.
- Investigate only supplied or explicitly approved sources. Do not execute
  target-project code or modify user files, databases, or infrastructure.
- Do not send evidence to an external model without user consent and an
  approved provider. Sanitize secrets and personal data.
- Avoid unnecessary dependencies and never commit API keys, credentials, or
  private incident data.
- Discuss substantial architecture or new external integrations before
  implementation.

## Pull Request Guidelines

- Explain what changed and why.
- Link the related issue when available.
- Include focused tests for behavior changes.
- Report the exact checks you ran and their results.
- Mention limitations or follow-up work.

## Reporting Bugs

Include:

- A short problem description
- Steps to reproduce
- Expected and actual behavior
- Relevant error messages or screenshots, with private data removed

## Community Guidelines

Be respectful and constructive. Welcome contributors of all experience
levels and follow the [Code of Conduct](CODE_OF_CONDUCT.md).
