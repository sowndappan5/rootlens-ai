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

Use Python 3.14+ and [uv](https://docs.astral.sh/uv/). LangGraph powers the
log-analyzer graph; LangChain integrations are added as needed.

Install the project dependencies:

```text
uv sync
```

Run the baseline tests from the repository root:

```text
uv run python -m unittest discover -s tests -v
```

## Repository layout

- `rootlens_ai/` — application package.
- `samples/incidents/application logs/` — sample logs with and without errors.
- `tests/` — automated tests.

## Log analyzer

Run the LangGraph log analyzer on the bundled sample or any `.log` file:

```text
uv run python main.py
uv run python main.py "samples/incidents/application logs/no_err.log"
```

The analyzer returns the original lines marked `ERROR`, `FATAL`, or
`CRITICAL` in an `errors` list. It does not infer a root cause.

## Stack-trace analyzer

`rootlens_ai.stack_trace_analyzer.analyze_stack_trace(trace_text)` parses
Python traceback text and returns the exception type, message, frames, and
original trace text. Unrecognized or missing details are returned as `None`
or an empty list.

## Combined analysis

`rootlens_ai.investigation_graph.analyze_incident()` runs the log and
stack-trace agents and builds source-linked evidence. Pass a LangChain chat
model to enable the supervisor:

```python
from rootlens_ai.investigation_graph import analyze_incident

# `llm` is your configured LangChain chat model.
result = analyze_incident(
    log_text=log_text,
    log_source_reference="application.log",
    available_sources=["code", "database"],
    supervisor_model=llm,
)
```

The supervisor returns one next step and the evidence IDs behind it; it does
not diagnose a root cause. If it chooses a source, the graph returns a source
request and does not connect to that source until a connector is implemented.
An omitted log or trace remains `None`. Evidence records have stable IDs,
source references, locations, timestamps when present, extracted content,
and original text.
Evidence content is sent to the configured LangChain model for routing, so
use a model approved for the incident data.
