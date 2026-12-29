import unittest
from pathlib import Path

from rootlens_ai.log_analyzer import analyze_log_text


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_LOGS = REPOSITORY_ROOT / "samples" / "incidents" / "application logs"


class LogAnalyzerTest(unittest.TestCase):
    def test_returns_error_lines_from_existing_log(self):
        log_text = (SAMPLE_LOGS / "err.log").read_text(encoding="utf-8")

        result = analyze_log_text(log_text)

        self.assertEqual(
            result,
            {
                "errors": [
                    "2026-12-29 10:02:18 ERROR Database connection timeout",
                    "2026-12-29 10:02:19 ERROR Failed to execute SQL query",
                    "2026-12-29 10:03:11 ERROR Payment gateway returned HTTP 500",
                    "2026-12-29 10:04:05 CRITICAL Memory usage exceeded safe limit",
                    "2026-12-29 10:04:06 FATAL Application shutting down",
                ]
            },
        )

    def test_returns_no_errors_for_info_records(self):
        log_text = (SAMPLE_LOGS / "no_err.log").read_text(encoding="utf-8")
        result = analyze_log_text(log_text)

        self.assertEqual(result, {"errors": []})


if __name__ == "__main__":
    unittest.main()
