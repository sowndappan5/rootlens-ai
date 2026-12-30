import unittest
from pathlib import Path

from rootlens_ai.investigation_graph import analyze_incident


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_LOG = (
    REPOSITORY_ROOT
    / "samples"
    / "incidents"
    / "application logs"
    / "err.log"
)


class InvestigationGraphTest(unittest.TestCase):
    def test_runs_both_agents_and_keeps_results_separate(self):
        log_text = SAMPLE_LOG.read_text(encoding="utf-8")
        trace_text = (
            "Traceback (most recent call last):\n"
            '  File "app.py", line 7, in run\n'
            "ValueError: bad input"
        )

        result = analyze_incident(log_text, trace_text)

        self.assertEqual(len(result["log_analysis"]["errors"]), 5)
        self.assertEqual(
            result["stack_trace_analysis"]["exception_type"],
            "ValueError",
        )
        self.assertEqual(
            result["stack_trace_analysis"]["frames"],
            [
                {
                    "file": "app.py",
                    "line": 7,
                    "function": "run",
                    "trace_line": 2,
                }
            ],
        )
        self.assertEqual(
            len(result["report"]["observed_facts"]),
            len(result["evidence"]),
        )

    def test_runs_log_agent_without_stack_trace(self):
        result = analyze_incident(
            log_text=SAMPLE_LOG.read_text(encoding="utf-8")
        )

        self.assertEqual(len(result["log_analysis"]["errors"]), 5)
        self.assertIsNone(result["stack_trace_analysis"])

    def test_runs_stack_trace_agent_without_logs(self):
        result = analyze_incident(
            stack_trace_text="LookupError: missing value"
        )

        self.assertIsNone(result["log_analysis"])
        self.assertEqual(
            result["stack_trace_analysis"]["exception_type"],
            "LookupError",
        )

    def test_preserves_legacy_positional_log_and_trace_arguments(self):
        result = analyze_incident(
            "ERROR request failed",
            "ValueError: bad input",
        )

        self.assertEqual(result["log_text"], "ERROR request failed")
        self.assertEqual(result["stack_trace_text"], "ValueError: bad input")

    def test_runs_intake_before_analysis_and_reports_missing_incident_details(self):
        result = analyze_incident(
            log_text="ERROR request failed",
            incident_description="Checkout is failing.",
        )

        self.assertEqual(
            result["incident_context"]["summary"],
            "Checkout is failing.",
        )
        self.assertEqual(
            result["report"]["status"],
            "needs_input",
        )
        self.assertEqual(len(result["report"]["intake_questions"]), 3)
        self.assertEqual(result["investigation_round"], 0)
        self.assertEqual(result["used_sources"], [])

    def test_correlates_error_lines_using_configured_incident_window(self):
        log_text = (
            "2026-01-01T10:00:00+00:00 ERROR database timeout\n"
            "2026-01-01T10:00:20+00:00 ERROR query failed\n"
            "2026-01-01T10:05:00+00:00 ERROR unrelated later failure"
        )

        result = analyze_incident(
            log_text=log_text,
            log_source_reference="app.log",
            incident_context={
                "functionality_failed": "Checkout",
                "expected_behavior": "Payment succeeds",
                "actual_behavior": "Payment fails",
                "time_window_start": "2026-01-01T09:59:00+00:00",
                "time_window_end": "2026-01-01T10:01:00+00:00",
            },
            correlation_window_seconds=30,
        )

        self.assertEqual(len(result["correlations"]), 1)
        self.assertEqual(
            result["correlations"][0]["strength"],
            "time_proximity",
        )
        self.assertEqual(
            result["correlations"][0]["evidence_ids"],
            ["evidence-001", "evidence-002"],
        )


if __name__ == "__main__":
    unittest.main()
