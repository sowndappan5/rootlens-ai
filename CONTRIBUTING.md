# Contributing

Thanks for helping improve RootLens AI. Contributions should preserve its
focus on evidence-backed, traceable, and appropriately uncertain
investigations, and keep agent responsibilities and graph state explicit.

## Development setup

Use Python 3.11 or newer. Create and activate a virtual environment as
described in the [README](README.md), then run the test suite from the
repository root:

```text
python -m unittest discover -s tests -v
```

The incident intake currently uses only the Python standard library.
LangGraph and LangChain are the selected frameworks for orchestration and
agent integrations; add their dependencies when implementing code that uses
them. Keep added dependencies narrowly scoped.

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
