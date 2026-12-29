# Contributing

Thanks for helping improve RootLens AI. Contributions should preserve its
focus on evidence-backed, traceable, and appropriately uncertain
investigations.

## Development setup

Use Python 3.11 or newer. Create and activate a virtual environment as
described in the [README](README.md), then run the test suite from the
repository root:

```text
python -m unittest discover -s tests -v
```

The project currently uses only the Python standard library. If a change
requires another dependency, explain why and keep it narrowly scoped.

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
