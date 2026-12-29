import unittest
from pathlib import Path

from rootlens_ai.evidence import validate_evidence
from rootlens_ai.investigation_graph import analyze_incident


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_LOG = (
    REPOSITORY_ROOT
    / "samples"
    / "incidents"
    / "application logs"
    / "err.log"
)


class EvidenceTest(unittest.TestCase):
    def test_records_are_stable_and_link_to_original_sources(self):
        log_text = SAMPLE_LOG.read_text(encoding="utf-8")
        trace_text = (
            "Traceback (most recent call last):\n"
            '  File "app.py", line 7, in run\n'
            "ValueError: bad input"
        )

        first = analyze_incident(
            log_text=log_text,
            stack_trace_text=trace_text,
            log_source_reference="err.log",
            stack_trace_source_reference="trace.txt",
        )
        second = analyze_incident(
            log_text=log_text,
            stack_trace_text=trace_text,
            log_source_reference="err.log",
            stack_trace_source_reference="trace.txt",
        )

        evidence = first["evidence"]
        self.assertEqual([item["evidence_id"] for item in evidence], [
            f"evidence-{index:03d}" for index in range(1, 8)
        ])
        self.assertEqual(
            [item["evidence_id"] for item in evidence],
            [item["evidence_id"] for item in second["evidence"]],
        )
        self.assertEqual(evidence[0]["source_type"], "log")
        self.assertEqual(evidence[0]["source_reference"], "err.log")
        self.assertEqual(evidence[0]["location"], "line:10")
        self.assertEqual(evidence[0]["timestamp"], "2026-12-29 10:02:18")
        self.assertEqual(evidence[0]["content"], evidence[0]["raw_text"])
        self.assertTrue(all(item["record_type"] == "observation" for item in evidence))
        self.assertEqual(evidence[5]["source_reference"], "trace.txt")
        self.assertEqual(evidence[5]["location"], "line:3")
        self.assertEqual(evidence[5]["raw_text"], "ValueError: bad input")
        self.assertEqual(evidence[6]["location"], "line:2")

    def test_rejects_evidence_without_provenance(self):
        record = {
            "evidence_id": "evidence-001",
            "source_type": "log",
            "source_reference": "",
            "location": "line:1",
            "timestamp": None,
            "record_type": "observation",
            "content": "ERROR failed",
            "raw_text": "ERROR failed",
        }

        with self.assertRaisesRegex(ValueError, "source reference"):
            validate_evidence([record])


if __name__ == "__main__":
    unittest.main()
