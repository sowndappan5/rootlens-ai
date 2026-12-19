# Contributing to RootLens AI

Thank you for your interest in contributing! We welcome contributions from developers of all experience levels.

## Ways to Contribute

- Report bugs
- Suggest features
- Improve documentation
- Fix existing issues
- Add features
- Write tests

## Getting Started

1. Fork the repository and clone your fork.
2. Install Python 3.11+, `uv`, Node.js 20+, and npm.
3. Install dependencies:

   ```powershell
   uv sync --group dev
   cd frontend
   npm ci
   ```

4. Start the backend from the repository root:

   ```powershell
   uv run uvicorn rootlens.api.app:app --host 127.0.0.1 --port 8000
   ```

5. In another terminal, start the frontend from `frontend`:

   ```powershell
   npm run dev
   ```

6. Open `http://localhost:5173`. External AI is optional; the application works locally without provider credentials.

## Finding Issues

Check the GitHub Issues section for work labeled **good first issue**, **help wanted**, **bug**, or **enhancement**. If an issue is unclear, ask before starting a large change.

## Development Workflow

1. Create a branch for your change.
2. Make a focused change.
3. Add or update tests.
4. Run checks:

   ```powershell
   uv run pytest -q
   uv run ruff check .
   ```

   From `frontend`, also run:

   ```powershell
   npm test
   npm run build
   ```

5. Commit and push your branch.
6. Open a pull request describing the change and its test results.

## Coding Guidelines

- Follow the existing code style and keep changes focused.
- Write clear, maintainable code and add comments only when they clarify non-obvious behavior.
- Keep investigation read-only: do not execute project code or modify user files, databases, or infrastructure.
- Treat logs and source files as untrusted input; do not send evidence to an external model without explicit user consent.
- Describe uncertain findings as hypotheses and keep them tied to evidence.
- Avoid unnecessary dependencies and protect secrets; never commit API keys or customer data.
- LangChain, LangGraph, multi-agent workflows, and MCP are not current dependencies. Discuss substantial architecture changes before adding them.

## Pull Request Guidelines

- Explain what changed and why.
- Link the related issue when available.
- Include tests for behavior changes.
- Report the exact checks you ran and their results.
- Mention limitations or follow-up work.

## Reporting Bugs

Include:

- A short problem description
- Steps to reproduce
- Expected and actual behavior
- Relevant error messages or screenshots, with private data removed

## Community Guidelines

Be respectful and constructive. Welcome contributors of all experience levels.
