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
            _record(
                "evidence-001",
                "log",
                "service=checkout request_id=req-42. status=500",
                "2026-01-01T10:00:00Z",
            ),
            _record(
                "evidence-002",
                "stack_trace",
                '"service.name": "payments" traceId=tr-9 requestId=req-42',
                "2026-01-01T10:00:01Z",
            ),
            _record(
                "evidence-003",
                "log",
                "service_name=worker trace_id=tr-9",
                "2026-01-01T10:00:02Z",
            ),
        ]

        correlations = correlate_evidence(records, time_window_seconds=0)

        self.assertEqual(len(correlations), 2)
        self.assertEqual(
            correlations[0]["evidence_ids"],
            ["evidence-001", "evidence-002"],
        )
        self.assertEqual(correlations[0]["identifier_type"], "request_id")
        self.assertEqual(
            correlations[0]["evidence_context"],
            [
                {
                    "evidence_id": "evidence-001",
                    "service_names": ["checkout"],
                    "timestamp": "2026-01-01T10:00:00Z",
                },
                {
                    "evidence_id": "evidence-002",
                    "service_names": ["payments"],
                    "timestamp": "2026-01-01T10:00:01Z",
                },
            ],
        )
        self.assertEqual(correlations[1]["identifier_type"], "trace_id")
        self.assertEqual(
            [
                context["service_names"]
                for context in correlations[1]["evidence_context"]
            ],
            [["payments"], ["worker"]],
        )
        self.assertIn("does not establish cause", correlations[0]["reason"])

    def test_marks_timestamp_only_associations_as_weak_and_excludes_code(self):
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

        correlations = correlate_evidence(records)

        self.assertEqual(len(correlations), 1)
        self.assertEqual(
            correlations[0]["evidence_ids"],
            ["evidence-001", "evidence-002"],
        )
        self.assertEqual(correlations[0]["strength"], "time_proximity")
        self.assertEqual(
            [
                context["timestamp"]
                for context in correlations[0]["evidence_context"]
            ],
            ["2026-01-01T10:00:00Z", "2026-01-01T10:00:00Z"],
        )
        self.assertIn("weak temporal association", correlations[0]["reason"])
        self.assertIn("not evidence that one caused", correlations[0]["reason"])

    def test_respects_incident_time_bounds_and_window_limit(self):
        records = [
            _record(
                "evidence-001",
                "log",
                "ERROR first",
                "2026-01-01T10:00:00+00:00",
            ),
            _record(
                "evidence-002",
                "log",
                "ERROR second",
                "2026-01-01T10:00:20+00:00",
            ),
            _record(
                "evidence-003",
                "log",
                "ERROR outside incident window",
                "2026-01-01T10:05:00+00:00",
            ),
        ]

        correlations = correlate_evidence(
            records,
            incident_start="2026-01-01T09:59:00+00:00",
            incident_end="2026-01-01T10:01:00+00:00",
        )

        self.assertEqual(len(correlations), 1)
        self.assertEqual(correlations[0]["time_delta_seconds"], 20.0)

    def test_rejects_unbounded_temporal_window(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 300"):
            correlate_evidence([], time_window_seconds=301)


if __name__ == "__main__":
    unittest.main()
