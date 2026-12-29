# RootLens AI

RootLens AI helps developers investigate software failures by collecting
diagnostic evidence, connecting related clues, and reporting plausible causes
with traceable support. It is designed to distinguish observations from
hypotheses, surface missing or conflicting evidence, and abstain when the
evidence is insufficient.

The investigation workflow is to accept an incident and diagnostic inputs,
extract source-linked evidence, correlate records using reliable identifiers,
evaluate possible explanations, and produce a report with evidence references,
uncertainty, and practical next steps. The system prioritizes correctness and
transparency over confident-sounding conclusions. Integrations are read-only by
default, and sources are accessed only when relevant and authorized.

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and contribution
guidelines.

## Development setup

The initial foundation uses Python 3.11+ and the standard library only.

Create and activate a virtual environment:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux, use `python3 -m venv .venv` and
`source .venv/bin/activate`.

Run the baseline tests from the repository root:

```text
python -m unittest discover -s tests -v
```

## Repository layout

- `rootlens_ai/` — application package.
- `tests/` — automated tests.
