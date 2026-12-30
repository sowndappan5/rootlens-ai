import unittest
from typing import Literal

from rootlens_ai.correlation import correlate_evidence
from rootlens_ai.evidence import EvidenceRecord


def _record(
    evidence_id: str,
    source_type: Literal["log", "stack_trace", "code"],
    raw_text: str,
    timestamp: str | None = None,
) -> EvidenceRecord:
    return {
        "evidence_id": evidence_id,
        "source_type": source_type,
        "source_reference": f"{source_type}.log",
        "location": "line:1",
        "timestamp": timestamp,
        "record_type": "observation",
        "content": raw_text,
        "raw_text": raw_text,
    }


class CorrelationTest(unittest.TestCase):
    def test_links_records_sharing_request_or_trace_ids(self):
        records = [
            _record("evidence-001", "log", "request_id=req-42. status=500"),
            _record("evidence-002", "stack_trace", "traceId=tr-9 requestId=req-42"),
            _record("evidence-003", "log", "trace_id=tr-9"),
        ]

        correlations = correlate_evidence(records)

        self.assertEqual(len(correlations), 2)
        self.assertEqual(
            correlations[0]["evidence_ids"],
            ["evidence-001", "evidence-002"],
        )
        self.assertEqual(correlations[0]["identifier_type"], "request_id")
        self.assertEqual(correlations[1]["identifier_type"], "trace_id")
        self.assertIn("does not establish cause", correlations[0]["reason"])

    def test_does_not_correlate_only_by_timestamp_or_code_text(self):
        records = [
            _record(
                "evidence-001",
                "log",
                "request_id=req-42",
                "2026-01-01T10:00:00Z",
            ),
            _record(
                "evidence-002",
                "log",
                "request_id=req-43",
                "2026-01-01T10:00:00Z",
            ),
            _record("evidence-003", "code", "request_id=req-42"),
        ]

        self.assertEqual(correlate_evidence(records), [])


if __name__ == "__main__":
    unittest.main()
