import unittest

from rootlens_ai.hypothesis_verifier import build_verification_node


class FakeModel:
    def __init__(self, response):
        self.response = response
        self.prompt = ""

    def with_structured_output(self, schema):
        return self

    def invoke(self, prompt):
        self.prompt = prompt
        return self.response


EVIDENCE = [
    {
        "evidence_id": "evidence-001",
        "source_type": "log",
        "source_reference": "app.log",
        "location": "line:4",
        "timestamp": None,
        "record_type": "observation",
        "content": "ERROR database timeout",
        "raw_text": "ERROR database timeout",
    }
]
HYPOTHESES = [
    {
        "hypothesis_id": "hypothesis-001",
        "statement": "A database call may have timed out.",
        "evidence_ids": ["evidence-001"],
    }
]


class HypothesisVerifierTest(unittest.TestCase):
    def test_returns_evidence_cited_assessment(self):
        model = FakeModel(
            {
                "results": [
                    {
                        "hypothesis_id": "hypothesis-001",
                        "status": "supported",
                        "reason": "The log explicitly reports a database timeout.",
                        "evidence_ids": ["evidence-001"],
                    }
                ]
            }
        )

        result = build_verification_node(model)(
            {"evidence": EVIDENCE, "hypotheses": HYPOTHESES}
        )

        self.assertEqual(result["verifications"][0]["status"], "supported")
        self.assertEqual(
            result["verifications"][0]["evidence_ids"],
            ["evidence-001"],
        )
        self.assertIn("Do not treat correlation", model.prompt)

    def test_rejects_unknown_evidence_reference(self):
        model = FakeModel(
            {
                "results": [
                    {
                        "hypothesis_id": "hypothesis-001",
                        "status": "supported",
                        "reason": "Unsupported citation.",
                        "evidence_ids": ["not-real"],
                    }
                ]
            }
        )

        with self.assertRaisesRegex(ValueError, "unknown evidence ID"):
            build_verification_node(model)(
                {"evidence": EVIDENCE, "hypotheses": HYPOTHESES}
            )

    def test_rejects_incomplete_verification_results(self):
        model = FakeModel({"results": []})

        with self.assertRaisesRegex(ValueError, "omitted hypothesis"):
            build_verification_node(model)(
                {"evidence": EVIDENCE, "hypotheses": HYPOTHESES}
            )

    def test_does_not_call_model_without_hypotheses(self):
        model = FakeModel({"results": []})

        result = build_verification_node(model)(
            {"evidence": EVIDENCE, "hypotheses": []}
        )

        self.assertEqual(result["verifications"], [])
        self.assertEqual(model.prompt, "")


if __name__ == "__main__":
    unittest.main()
