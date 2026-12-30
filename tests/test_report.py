import unittest

from rootlens_ai.report import build_investigation_report


class ReportTest(unittest.TestCase):
    def test_separates_observations_hypotheses_and_verified_findings(self):
        evidence = [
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
        hypotheses = [
            {
                "hypothesis_id": "hypothesis-001",
                "statement": "A database call may have timed out.",
                "evidence_ids": ["evidence-001"],
            },
            {
                "hypothesis_id": "hypothesis-002",
                "statement": "The caller may have sent an invalid request.",
                "evidence_ids": ["evidence-001"],
            },
        ]

        report = build_investigation_report(
            {
                "evidence": evidence,
                "hypotheses": hypotheses,
                "verifications": [
                    {
                        "hypothesis_id": "hypothesis-001",
                        "statement": hypotheses[0]["statement"],
                        "status": "supported",
                        "reason": "The record explicitly names a database timeout.",
                        "evidence_ids": ["evidence-001"],
                    },
                    {
                        "hypothesis_id": "hypothesis-002",
                        "statement": hypotheses[1]["statement"],
                        "status": "insufficient",
                        "reason": "No request payload evidence is available.",
                        "evidence_ids": [],
                    },
                ],
            }
        )

        self.assertEqual(report["status"], "findings_available")
        self.assertEqual(report["observed_facts"], evidence)
        self.assertEqual(len(report["hypotheses"]), 2)
        self.assertEqual(len(report["verified_findings"]), 1)
        self.assertEqual(
            report["unverified_hypotheses"][0]["verification_status"],
            "insufficient",
        )
        self.assertIn("not proof of causation", report["verification_note"])

    def test_reports_absence_of_observations(self):
        report = build_investigation_report({})

        self.assertEqual(report["status"], "evidence_only")
        self.assertEqual(report["observed_facts"], [])
        self.assertEqual(report["evidence_gaps"], ["No observations were collected."])

    def test_preserves_requested_source_as_an_evidence_gap(self):
        report = build_investigation_report(
            {
                "source_request": {
                    "source": "database",
                    "reason": "Inspect database evidence.",
                    "evidence_ids": ["evidence-001"],
                }
            }
        )

        self.assertEqual(report["status"], "source_requested")
        self.assertIn(
            "Additional database evidence was requested:",
            report["evidence_gaps"][0],
        )


if __name__ == "__main__":
    unittest.main()
