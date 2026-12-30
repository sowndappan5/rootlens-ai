import unittest

from rootlens_ai.hypothesis_agent import build_hypothesis_node
from rootlens_ai.evidence import EvidenceRecord


class FakeModel:
    def __init__(self, response):
        self.response = response
        self.prompt = ""

    def with_structured_output(self, schema):
        return self

    def invoke(self, prompt):
        self.prompt = prompt
        return self.response


def _evidence(evidence_id: str = "evidence-001") -> list[EvidenceRecord]:
    return [
        {
            "evidence_id": evidence_id,
            "source_type": "log",
            "source_reference": "app.log",
            "location": "line:4",
            "timestamp": None,
            "record_type": "observation",
            "content": "ERROR request failed",
            "raw_text": "ERROR request failed",
        }
    ]


class HypothesisAgentTest(unittest.TestCase):
    def test_returns_grounded_hypotheses_with_stable_ids(self):
        model = FakeModel(
            {
                "hypotheses": [
                    {
                        "statement": "A request handler may have failed.",
                        "evidence_ids": ["evidence-001"],
                    }
                ]
            }
        )

        result = build_hypothesis_node(model)(
            {"evidence": _evidence(), "correlations": []}
        )

        self.assertEqual(
            result["hypotheses"],
            [
                {
                    "hypothesis_id": "hypothesis-001",
                    "statement": "A request handler may have failed.",
                    "evidence_ids": ["evidence-001"],
                }
            ],
        )
        self.assertIn("ERROR request failed", model.prompt)

    def test_rejects_unknown_evidence_reference(self):
        model = FakeModel(
            {
                "hypotheses": [
                    {
                        "statement": "A database call may have timed out.",
                        "evidence_ids": ["not-real"],
                    }
                ]
            }
        )

        with self.assertRaisesRegex(ValueError, "unknown evidence ID"):
            build_hypothesis_node(model)({"evidence": _evidence()})

    def test_rejects_hypotheses_without_evidence(self):
        model = FakeModel(
            {
                "hypotheses": [
                    {
                        "statement": "A failure occurred.",
                        "evidence_ids": [],
                    }
                ]
            }
        )

        with self.assertRaisesRegex(ValueError, "must cite evidence IDs"):
            build_hypothesis_node(model)({"evidence": _evidence()})

    def test_does_not_call_model_without_evidence(self):
        model = FakeModel({"hypotheses": []})

        result = build_hypothesis_node(model)({"evidence": []})

        self.assertEqual(result["hypotheses"], [])
        self.assertEqual(model.prompt, "")


if __name__ == "__main__":
    unittest.main()
