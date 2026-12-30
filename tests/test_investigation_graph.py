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


if __name__ == "__main__":
    unittest.main()
