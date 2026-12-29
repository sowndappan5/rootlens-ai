import argparse
from pathlib import Path

from rootlens_ai.investigation_graph import analyze_incident


SAMPLE_LOG = (
    Path(__file__).parent
    / "samples"
    / "incidents"
    / "application logs"
    / "err.log"
)


def main():
    parser = argparse.ArgumentParser(description="Find error records in a log file.")
    parser.add_argument(
        "log_file",
        nargs="?",
        type=Path,
        default=SAMPLE_LOG,
        help="log file to analyze (defaults to the bundled error sample)",
    )
    args = parser.parse_args()

    result = analyze_incident(
        log_text=args.log_file.read_text(encoding="utf-8"),
        log_source_reference=str(args.log_file),
    )
    for error in result["log_analysis"]["errors"]:
        print(error)


if __name__ == "__main__":
    main()
