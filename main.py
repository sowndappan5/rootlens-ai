import argparse
from pathlib import Path

from rootlens_ai.log_analyzer import analyze_log_text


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

    log_text = args.log_file.read_text(encoding="utf-8")
    result = analyze_log_text(log_text)
    for error in result["errors"]:
        print(error)


if __name__ == "__main__":
    main()
