# Contributing

Thanks for helping improve RootLens AI. Contributions should preserve its
focus on evidence-backed, traceable, and appropriately uncertain
investigations, and keep agent responsibilities and graph state explicit.

## Development setup

Use Python 3.14 or newer and install dependencies with `uv sync` as
described in the [README](README.md). Run the test suite from the
repository root:

```text
uv run python -m unittest discover -s tests -v
```

Keep LangGraph state and agent outputs simple and evidence-linked. Use
LangChain model integrations only when a task actually requires model
reasoning; deterministic extraction should remain deterministic.

## Pull requests

- Create a short-lived branch named for the change, such as
  `feature/log-parsing`, `fix/input-validation`, or `docs/setup`.
- Keep each pull request focused and describe the problem, approach, and
  behavior changed.
- Add or update focused tests and report the commands you ran.
- Preserve source references for findings and distinguish observed evidence
  from interpretations.
- Keep external integrations read-only unless a change is explicitly reviewed
  and approved to do otherwise.
- Request review before merging.
