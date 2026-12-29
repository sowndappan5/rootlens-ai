import argparse
from pathlib import Path

from rootlens_ai.intake import load_incident
from rootlens_ai.log_analyzer import analyze_log_text


SAMPLE_MANIFEST = (
    Path(__file__).parent
    / "samples"
    / "incidents"
    / "checkout-timeout"
    / "incident.json"
)


def main():
    parser = argparse.ArgumentParser(description="Find error records in an incident's logs.")
    parser.add_argument(
        "incident",
        nargs="?",
        type=Path,
        default=SAMPLE_MANIFEST,
        help="incident JSON manifest (defaults to the checkout-timeout sample)",
    )
    args = parser.parse_args()

    incident = load_incident(args.incident)
    errors = [
        line
        for log in incident.logs
        for line in analyze_log_text(log.content)["errors"]
    ]

    if errors:
        print("\n".join(errors))
    else:
        print("No error records found.")


if __name__ == "__main__":
    main()
