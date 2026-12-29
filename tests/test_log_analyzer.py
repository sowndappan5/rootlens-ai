import unittest
from pathlib import Path

from rootlens_ai.intake import load_incident
from rootlens_ai.log_analyzer import analyze_log_text


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class LogAnalyzerTest(unittest.TestCase):
    def test_returns_error_lines_from_sample_incident(self):
        manifest = (
            REPOSITORY_ROOT
            / "samples"
            / "incidents"
            / "checkout-timeout"
            / "incident.json"
        )
        incident = load_incident(manifest)

        result = analyze_log_text(incident.logs[0].content)

        self.assertEqual(result, {"errors": incident.logs[0].content.splitlines()})

    def test_returns_no_errors_for_info_records(self):
        result = analyze_log_text("2026-12-29T14:35:12Z INFO payment-api ready")

        self.assertEqual(result, {"errors": []})


if __name__ == "__main__":
    unittest.main()
