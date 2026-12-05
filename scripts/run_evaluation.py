import json

from rootlens.evaluation import run_evaluation

if __name__ == "__main__":
    print(json.dumps(run_evaluation(), indent=2))
