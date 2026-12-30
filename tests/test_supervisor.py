import unittest
from pathlib import Path

from rootlens_ai.investigation_graph import (
    analyze_incident,
    get_investigation_graph_mermaid,
)
from rootlens_ai.evidence_sources import (
    EvidenceSourceRegistry,
    SourceCollectionRequest,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
COMPLETE_INCIDENT_CONTEXT = {
    "functionality_failed": "Payment checkout",
    "expected_behavior": "Payment succeeds",
    "actual_behavior": "The operation fails",
}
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


class FakeDatabaseSource:
    source_name = "database"

    def __init__(self):
        self.requests = []

    def collect(self, request: SourceCollectionRequest):
        self.requests.append(request)
        return [
            {
                "evidence_id": "database-001",
                "source_type": "database",
                "source_reference": "readonly:incidents",
                "location": "row:1",
                "timestamp": None,
                "record_type": "observation",
                "content": "request_id=req-42 status=timeout",
                "raw_text": "request_id=req-42 status=timeout",
            }
        ]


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
            incident_context=COMPLETE_INCIDENT_CONTEXT,
        )

        self.assertEqual(result["status"], "source_requested")
        self.assertEqual(result["attempted_sources"], ["database"])
        self.assertEqual(result["used_sources"], [])
        self.assertEqual(result["investigation_round"], 1)
        self.assertEqual(
            result["source_request"],
            {
                "source": "database",
                "reason": "The log records a database connection timeout.",
                "evidence_ids": ["evidence-001"],
            },
        )
        self.assertIn("database", model.prompt)
        self.assertIn("Payment checkout", model.prompt)
        self.assertNotIn("2026-12-29 10:00:00 INFO", model.prompt)

    def test_missing_incident_details_are_returned_as_questions(self):
        model = FakeModel(
            {
                "next_action": "stop",
                "reason": "Should not be invoked before intake is complete.",
                "evidence_ids": [],
            }
        )

        result = analyze_incident(
            log_text="ERROR request failed",
            supervisor_model=model,
        )

        self.assertEqual(result["status"], "needs_input")
        self.assertEqual(len(result["report"]["intake_questions"]), 3)
        self.assertEqual(model.prompts, [])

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
                incident_context=COMPLETE_INCIDENT_CONTEXT,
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
                incident_context=COMPLETE_INCIDENT_CONTEXT,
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
                incident_context=COMPLETE_INCIDENT_CONTEXT,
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
            incident_context=COMPLETE_INCIDENT_CONTEXT,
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
            incident_context=COMPLETE_INCIDENT_CONTEXT,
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
            incident_context=COMPLETE_INCIDENT_CONTEXT,
        )

        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["code_context"][0]["status"], "resolved")
        self.assertEqual(result["code_context"][0]["source_reference"], "main.py")
        self.assertEqual(result["evidence"][-1]["source_type"], "code")
        self.assertEqual(result["investigation_round"], 2)
        self.assertEqual(result["attempted_sources"], ["code"])
        self.assertEqual(result["used_sources"], ["code"])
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

    def test_round_limit_stops_without_another_model_call(self):
        model = FakeModel(
            {
                "next_action": "code",
                "reason": "Inspect the traceback frame.",
                "evidence_ids": ["evidence-001"],
            }
        )
        trace_text = (
            "Traceback (most recent call last):\n"
            '  File "main.py", line 1, in main\n'
            "RuntimeError: failed"
        )

        result = analyze_incident(
            stack_trace_text=trace_text,
            available_sources=["code"],
            supervisor_model=model,
            source_root=REPOSITORY_ROOT,
            incident_context=COMPLETE_INCIDENT_CONTEXT,
            max_investigation_rounds=1,
        )

        self.assertEqual(result["status"], "round_limit_reached")
        self.assertEqual(result["investigation_round"], 1)
        self.assertEqual(len(model.prompts), 1)
        self.assertEqual(result["used_sources"], ["code"])
        self.assertIn(
            "maximum investigation rounds",
            result["report"]["evidence_gaps"][0],
        )

    def test_registered_source_collects_read_only_evidence_then_recorrelates(self):
        model = FakeModel(
            [
                {
                    "next_action": "database",
                    "reason": "Check the database record for this request.",
                    "evidence_ids": ["evidence-001"],
                },
                {
                    "next_action": "stop",
                    "reason": "The configured evidence checks are complete.",
                    "evidence_ids": ["evidence-001", "database-001"],
                },
            ]
        )
        source = FakeDatabaseSource()
        registry = EvidenceSourceRegistry([source])

        result = analyze_incident(
            log_text="ERROR request_id=req-42 database timeout",
            available_sources=["database"],
            supervisor_model=model,
            evidence_sources=registry,
            incident_context=COMPLETE_INCIDENT_CONTEXT,
        )

        self.assertEqual(result["status"], "stopped")
        self.assertEqual(len(source.requests), 1)
        self.assertEqual(source.requests[0]["evidence_ids"], ["evidence-001"])
        self.assertEqual(source.requests[0]["max_results"], 25)
        self.assertEqual(result["used_sources"], ["database"])
        self.assertEqual(result["attempted_sources"], ["database"])
        self.assertEqual(result["evidence"][-1]["source_type"], "database")
        self.assertEqual(len(result["correlations"]), 1)
        self.assertEqual(result["correlations"][0]["strength"], "shared_identifier")
        self.assertNotIn("source_request", result)

    def test_prevents_repeated_source_attempts(self):
        model = FakeModel(
            [
                {
                    "next_action": "code",
                    "reason": "Inspect the traceback frame.",
                    "evidence_ids": ["evidence-001"],
                },
                {
                    "next_action": "code",
                    "reason": "Inspect code again.",
                    "evidence_ids": ["evidence-003"],
                },
            ]
        )
        trace_text = (
            "Traceback (most recent call last):\n"
            '  File "main.py", line 1, in main\n'
            "RuntimeError: failed"
        )

        with self.assertRaisesRegex(ValueError, "unavailable source"):
            analyze_incident(
                stack_trace_text=trace_text,
                available_sources=["code"],
                supervisor_model=model,
                source_root=REPOSITORY_ROOT,
                incident_context=COMPLETE_INCIDENT_CONTEXT,
            )

        self.assertIn("available_sources=[]", model.prompts[1])

    def test_rejects_invalid_round_limit(self):
        with self.assertRaisesRegex(ValueError, "between 1 and 5"):
            analyze_incident(max_investigation_rounds=6)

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
                incident_context=COMPLETE_INCIDENT_CONTEXT,
            )

    def test_mermaid_includes_supervisor_and_code_context(self):
        model = FakeModel({})

        diagram = get_investigation_graph_mermaid(
            model,
            source_root=REPOSITORY_ROOT,
        )

        self.assertIn("intake", diagram)
        self.assertIn("supervisor", diagram)
        self.assertIn("correlate_evidence", diagram)
        self.assertIn("code_context", diagram)
        self.assertIn("hypothesis_generation", diagram)
        self.assertIn("hypothesis_verification", diagram)
        self.assertIn("report", diagram)
        self.assertIn("source_request", diagram)

    def test_uses_supervisor_model_for_intake_when_description_is_supplied(self):
        model = FakeModel(
            [
                {
                    "summary": "Checkout payment fails.",
                    "functionality_failed": "Checkout",
                    "expected_behavior": "Payment succeeds",
                    "actual_behavior": "Payment fails",
                    "environment": "production",
                    "time_window_start": None,
                    "time_window_end": None,
                    "reproduction_steps": None,
                },
                {
                    "next_action": "stop",
                    "reason": "No additional source is configured.",
                    "evidence_ids": ["evidence-001"],
                },
            ]
        )

        result = analyze_incident(
            log_text="ERROR Payment fails",
            incident_description=(
                "Checkout expected behavior Payment succeeds; actual behavior "
                "Payment fails in production."
            ),
            supervisor_model=model,
        )

        self.assertEqual(result["status"], "stopped")
        self.assertIn("Checkout", model.prompts[1])


if __name__ == "__main__":
    unittest.main()
