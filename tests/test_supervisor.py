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


class FakeModel:
    def __init__(self, response):
        self.response = response
        self.prompt = ""

    def with_structured_output(self, schema):
        return self

    def invoke(self, prompt):
        self.prompt = prompt
        return self.response


class SupervisorTest(unittest.TestCase):
    def test_requests_only_an_available_source(self):
        log_text = SAMPLE_LOG.read_text(encoding="utf-8")
        model = FakeModel(
            {
                "next_action": "database",
                "reason": "The log records a database connection timeout.",
                "evidence_ids": ["evidence-001"],
            }
        )

        result = analyze_incident(
            log_text=log_text,
            available_sources=["database"],
            supervisor_model=model,
        )

        self.assertEqual(result["status"], "source_requested")
        self.assertEqual(
            result["source_request"],
            {
                "source": "database",
                "reason": "The log records a database connection timeout.",
                "evidence_ids": ["evidence-001"],
            },
        )
        self.assertIn("database", model.prompt)
        self.assertNotIn("2026-12-29 10:00:00 INFO", model.prompt)

    def test_rejects_unavailable_source(self):
        model = FakeModel(
            {
                "next_action": "database",
                "reason": "Check the database.",
                "evidence_ids": [],
            }
        )

        with self.assertRaisesRegex(ValueError, "unavailable source"):
            analyze_incident(
                log_text="ERROR database timeout",
                available_sources=["code"],
                supervisor_model=model,
            )

    def test_rejects_unknown_evidence_reference(self):
        model = FakeModel(
            {
                "next_action": "code",
                "reason": "Inspect the failing call site.",
                "evidence_ids": ["not-real"],
            }
        )

        with self.assertRaisesRegex(ValueError, "unknown evidence ID"):
            analyze_incident(
                log_text="ERROR request failed",
                available_sources=["code"],
                supervisor_model=model,
            )

    def test_requires_evidence_to_request_a_source(self):
        model = FakeModel(
            {
                "next_action": "code",
                "reason": "Inspect the code.",
                "evidence_ids": [],
            }
        )

        with self.assertRaisesRegex(ValueError, "must cite evidence IDs"):
            analyze_incident(
                log_text="ERROR request failed",
                available_sources=["code"],
                supervisor_model=model,
            )

    def test_can_request_input_when_no_source_is_available(self):
        model = FakeModel(
            {
                "next_action": "request_input",
                "reason": "No connected source can explain the failure yet.",
                "evidence_ids": ["evidence-001"],
            }
        )

        result = analyze_incident(
            log_text="ERROR request failed",
            supervisor_model=model,
        )

        self.assertEqual(result["status"], "needs_input")
        self.assertNotIn("source_request", result)

    def test_can_stop_when_no_more_source_is_needed(self):
        model = FakeModel(
            {
                "next_action": "stop",
                "reason": "The available evidence is sufficient for this stage.",
                "evidence_ids": ["evidence-001"],
            }
        )

        result = analyze_incident(
            log_text="ERROR request failed",
            supervisor_model=model,
        )

        self.assertEqual(result["status"], "stopped")
        self.assertNotIn("source_request", result)


if __name__ == "__main__":
    unittest.main()
