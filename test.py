import os
from pathlib import Path
from pprint import pprint
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from rootlens_ai.investigation_graph import analyze_incident

load_dotenv()

llm = ChatOpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
    model="openai/gpt-oss-20b",
)

log_path = Path(r"data/application.log")
traceback_text = '''Traceback (most recent call last):
  File "your_module.py", line 42, in handle_request
    do_work()
RuntimeError: replace with the real exception
'''

result = analyze_incident(
    log_text=log_path.read_text(encoding="utf-8"),
    log_source_reference=str(log_path),
    stack_trace_text=traceback_text,
    stack_trace_source_reference="incident traceback",
    available_sources=["code"],
    source_root=Path.cwd(),  # approved local project root
    supervisor_model=llm,
)
pprint(result["report"])