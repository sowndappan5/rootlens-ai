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

### Which agents use AI?

- **Deterministic:** Log Analyzer finds marked error lines; Stack-Trace
  Analyzer extracts exceptions and frames; Evidence Builder preserves source
  locations; Code Context reads bounded excerpts under an approved project
  root. These agents do not need an LLM.
- **AI:** Supervisor examines the collected evidence and chooses one next
  action. It does not diagnose the root cause. Future hypothesis generation
  may use AI, while source retrieval, evidence correlation, and report
  formatting should remain deterministic.
- **Not connected yet:** Database and network choices return a source request;
  they do not query those systems.

### LangGraph flow

The log and stack-trace agents run in parallel, then evidence is built and
sent to the Supervisor. The Supervisor can route to Code Context (when a
source root is approved), return a database/network source request, ask for
input, or stop. Each invocation makes at most one routing decision; source
requests do not trigger unimplemented connectors.

Use the configured Groq-compatible LangChain model to print the Mermaid
source for the graph. Printing the string does not call the model:

```python
import os

from langchain_openai import ChatOpenAI
from rootlens_ai.investigation_graph import get_investigation_graph_mermaid

llm = ChatOpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
    model="openai/gpt-oss-20b",
)

print(get_investigation_graph_mermaid(llm, source_root="."))
```

The printed Mermaid text can be rendered by a Mermaid viewer. To run an
investigation, call `analyze_incident(..., supervisor_model=llm,
available_sources=["code"], source_root=".")`; include a stack trace for
Code Context to retrieve frame excerpts. The supervisor receives evidence
content, so use a model approved for the incident data.
