import argparse
import json
from pathlib import Path

from rootlens.evaluation import run_evaluation

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RootLens synthetic regression benchmark.")
    parser.add_argument("--output", type=Path, help="Optional path to save the JSON report.")
    args = parser.parse_args()
    report = json.dumps(run_evaluation(), indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")
    print(report)
