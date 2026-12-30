import unittest
from pathlib import Path

from rootlens_ai.investigation_graph import (
    analyze_incident,
    get_investigation_graph_mermaid,
)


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
        self.responses = response if isinstance(response, list) else [response]
        self.prompt = ""
        self.prompts = []

    def with_structured_output(self, schema):
        return self

    def invoke(self, prompt):
        self.prompt = prompt
        self.prompts.append(prompt)
        if len(self.responses) > 1:
            return self.responses.pop(0)
        return self.responses[0]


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
                source_root=REPOSITORY_ROOT,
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
                source_root=REPOSITORY_ROOT,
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
                source_root=REPOSITORY_ROOT,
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
        self.assertEqual(
            result["report"]["decision_reason"],
            "No connected source can explain the failure yet.",
        )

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

    def test_runs_deterministic_code_context_after_supervisor_selects_code(self):
        model = FakeModel(
            [
                {
                    "next_action": "code",
                    "reason": "The traceback points to the failing source line.",
                    "evidence_ids": ["evidence-003"],
                },
                {
                    "next_action": "hypothesis",
                    "reason": "The local source excerpt completes this evidence pass.",
                    "evidence_ids": ["evidence-003"],
                },
            ]
        )
        hypothesis_model = FakeModel(
            {
                "hypotheses": [
                    {
                        "statement": "The failure may originate in main().",
                        "evidence_ids": ["evidence-004"],
                    }
                ]
            }
        )
        verifier_model = FakeModel(
            {
                "results": [
                    {
                        "hypothesis_id": "hypothesis-001",
                        "status": "insufficient",
                        "reason": "The excerpt alone cannot confirm the failure cause.",
                        "evidence_ids": ["evidence-004"],
                    }
                ]
            }
        )
        trace_text = (
            "Traceback (most recent call last):\n"
            '  File "main.py", line 1, in main\n'
            "RuntimeError: failed request_id=req-42"
        )

        result = analyze_incident(
            log_text="ERROR request_id=req-42 database timeout",
            stack_trace_text=trace_text,
            available_sources=["code"],
            supervisor_model=model,
            source_root=REPOSITORY_ROOT,
            hypothesis_model=hypothesis_model,
            verifier_model=verifier_model,
        )

        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["code_context"][0]["status"], "resolved")
        self.assertEqual(result["code_context"][0]["source_reference"], "main.py")
        self.assertEqual(result["evidence"][-1]["source_type"], "code")
        self.assertEqual(len(result["correlations"]), 1)
        self.assertEqual(
            result["hypotheses"][0]["evidence_ids"],
            ["evidence-004"],
        )
        self.assertEqual(
            result["verifications"][0]["status"],
            "insufficient",
        )
        self.assertEqual(
            result["report"]["unverified_hypotheses"][0]["verification_status"],
            "insufficient",
        )
        self.assertIn("request_id", model.prompts[0])
        self.assertIn("correlations=", model.prompts[0])
        self.assertIn("available_sources=[]", model.prompts[1])

    def test_code_source_requires_an_approved_root(self):
        model = FakeModel(
            {
                "next_action": "stop",
                "reason": "No investigation step is available.",
                "evidence_ids": [],
            }
        )

        with self.assertRaisesRegex(ValueError, "source_root is required"):
            analyze_incident(
                available_sources=["code"],
                supervisor_model=model,
            )

    def test_mermaid_includes_supervisor_and_code_context(self):
        model = FakeModel({})

        diagram = get_investigation_graph_mermaid(
            model,
            source_root=REPOSITORY_ROOT,
        )

        self.assertIn("supervisor", diagram)
        self.assertIn("correlate_evidence", diagram)
        self.assertIn("code_context", diagram)
        self.assertIn("hypothesis_generation", diagram)
        self.assertIn("hypothesis_verification", diagram)
        self.assertIn("report", diagram)
        self.assertIn("source_request", diagram)


if __name__ == "__main__":
    unittest.main()
