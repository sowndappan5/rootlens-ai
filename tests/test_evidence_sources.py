import unittest

from rootlens_ai.evidence_sources import (
    EvidenceSourceRegistry,
    MAX_SOURCE_RECORDS,
    SourceCollectionRequest,
)


class FakeDatabaseSource:
    source_name = "database"

    def __init__(self, records):
        self.records = records
        self.request = None

    def collect(self, request: SourceCollectionRequest):
        self.request = request
        return self.records


def _record(
    evidence_id: str = "database-001",
    source_type: str = "database",
) -> dict[str, object]:
    return {
        "evidence_id": evidence_id,
        "source_type": source_type,
        "source_reference": "readonly:incidents",
        "location": "row:1",
        "timestamp": None,
        "record_type": "observation",
        "content": "request_id=req-42 status=timeout",
        "raw_text": "request_id=req-42 status=timeout",
    }


def _request(max_results: int = 25) -> SourceCollectionRequest:
    return {
        "source": "database",
        "reason": "Check the incident record.",
        "evidence_ids": ["evidence-001"],
        "incident_context": {
            "summary": None,
            "functionality_failed": "Checkout",
            "expected_behavior": "Payment succeeds",
            "actual_behavior": "Payment timed out",
            "environment": None,
            "time_window_start": None,
            "time_window_end": None,
            "reproduction_steps": None,
        },
        "evidence": [],
        "max_results": max_results,
    }


class EvidenceSourceRegistryTest(unittest.TestCase):
    def test_collects_and_validates_source_linked_records(self):
        source = FakeDatabaseSource([_record()])
        registry = EvidenceSourceRegistry([source])

        result = registry.collect(_request(), [])

        self.assertEqual(registry.source_names, ["database"])
        self.assertEqual(result[0]["evidence_id"], "database-001")
        self.assertEqual(source.request["max_results"], MAX_SOURCE_RECORDS)

    def test_rejects_collector_evidence_with_wrong_source_type(self):
        registry = EvidenceSourceRegistry(
            [FakeDatabaseSource([_record(source_type="network")])]
        )

        with self.assertRaisesRegex(ValueError, "tagged as"):
            registry.collect(_request(), [])

    def test_rejects_duplicate_evidence_ids(self):
        registry = EvidenceSourceRegistry([FakeDatabaseSource([_record()])])

        with self.assertRaisesRegex(ValueError, "duplicate ID"):
            registry.collect(
                _request(),
                [_record(evidence_id="database-001", source_type="database")],
            )

    def test_enforces_result_limit(self):
        records = [_record(f"database-{index:03d}") for index in range(2)]
        registry = EvidenceSourceRegistry([FakeDatabaseSource(records)])

        with self.assertRaisesRegex(ValueError, "exceeded its result limit"):
            registry.collect(_request(max_results=1), [])

    def test_rejects_unreasonable_result_limit(self):
        registry = EvidenceSourceRegistry([FakeDatabaseSource([])])

        with self.assertRaisesRegex(ValueError, "between 1 and 25"):
            registry.collect(_request(max_results=MAX_SOURCE_RECORDS + 1), [])

    def test_rejects_duplicate_connector_registration(self):
        source = FakeDatabaseSource([])
        with self.assertRaisesRegex(ValueError, "already registered"):
            EvidenceSourceRegistry([source, source])


if __name__ == "__main__":
    unittest.main()
