# RootLens AI

RootLens AI is a multi-agent software incident investigation platform
designed around LangGraph and LangChain. It coordinates specialized
investigation work over diagnostic evidence, connects related clues, and
reports plausible causes with traceable support. It distinguishes
observations from hypotheses, surfaces missing or conflicting evidence, and
abstains when the evidence is insufficient.

The investigation workflow is to accept an incident and diagnostic inputs,
extract source-linked evidence, correlate records using reliable identifiers,
evaluate possible explanations, and produce a report with evidence references,
uncertainty, and practical next steps. The system prioritizes correctness and
transparency over confident-sounding conclusions. LangGraph will provide
stateful agent orchestration, while LangChain will provide model and tool
integrations. Integrations are read-only by default, and sources are accessed
only when relevant and authorized. The initial intake layer is kept
framework-independent.

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and contribution
guidelines.

## Development setup

The intake module uses Python 3.11+ and the standard library. LangGraph and
LangChain are the selected orchestration and agent frameworks; they will be
added to the runtime as the graph and agents are implemented.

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
- `samples/` — sample incident manifests and original diagnostic inputs.
- `tests/` — automated tests.

## Incident input

`rootlens_ai.intake.load_incident()` accepts a UTF-8 JSON manifest with a
required description and optional references to local diagnostic files:

```json
{
  "description": "Checkout requests are failing.",
  "logs": ["application.log"],
  "stack_trace_file": "stack_trace.txt"
}
```

Log files use the `.log` extension and stack traces use `.txt`. References
must stay in the manifest's directory; each diagnostic file is limited to
1 MiB and the manifest to 64 KiB. Original text and relative source references
are retained in the loaded incident. See
`samples/incidents/checkout-timeout/incident.json` and
`samples/incidents/worker-config-reload/incident.json` for examples.
