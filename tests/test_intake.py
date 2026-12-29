import json
import tempfile
import unittest
from pathlib import Path

from rootlens_ai.intake import IncidentInputError, load_incident


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_MANIFEST = (
    REPOSITORY_ROOT
    / "samples"
    / "incidents"
    / "checkout-timeout"
    / "incident.json"
)


class IncidentIntakeTest(unittest.TestCase):
    def test_loads_sample_and_preserves_original_sources(self):
        incident = load_incident(SAMPLE_MANIFEST)

        self.assertIn("Checkout requests", incident.description)
        self.assertEqual(len(incident.logs), 1)
        self.assertEqual(incident.logs[0].source_reference, "application.log")
        self.assertIn("request_id=req-8f31", incident.logs[0].content)
        self.assertIsNotNone(incident.stack_trace)
        self.assertEqual(incident.stack_trace.source_reference, "stack_trace.txt")
        self.assertIn("ReadTimeout", incident.stack_trace.content)

    def test_loads_incident_without_optional_stack_trace(self):
        manifest = (
            REPOSITORY_ROOT
            / "samples"
            / "incidents"
            / "worker-config-reload"
            / "incident.json"
        )

        incident = load_incident(manifest)

        self.assertEqual(len(incident.logs), 1)
        self.assertIsNone(incident.stack_trace)

    def test_rejects_malformed_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "incident.json"
            manifest.write_text("{", encoding="utf-8")

            with self.assertRaisesRegex(IncidentInputError, "invalid JSON"):
                load_incident(manifest)

    def test_rejects_unsupported_source_type(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "application.txt").write_text("log text", encoding="utf-8")
            manifest = root / "incident.json"
            manifest.write_text(
                json.dumps({"description": "Failure", "logs": ["application.txt"]}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(IncidentInputError, r"\.log extension"):
                load_incident(manifest)

    def test_rejects_paths_outside_manifest_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "incident"
            root.mkdir()
            (Path(directory) / "outside.log").write_text("log", encoding="utf-8")
            manifest = root / "incident.json"
            manifest.write_text(
                json.dumps({"description": "Failure", "logs": ["../outside.log"]}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(IncidentInputError, "stay within"):
                load_incident(manifest)

    def test_rejects_oversized_source_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "application.log").write_bytes(b"x" * (1024 * 1024 + 1))
            manifest = root / "incident.json"
            manifest.write_text(
                json.dumps({"description": "Failure", "logs": ["application.log"]}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(IncidentInputError, "exceeds the"):
                load_incident(manifest)

    def test_rejects_empty_description(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "incident.json"
            manifest.write_text(
                json.dumps({"description": "  "}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(IncidentInputError, "non-empty"):
                load_incident(manifest)


if __name__ == "__main__":
    unittest.main()
