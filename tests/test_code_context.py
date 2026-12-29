import tempfile
import unittest
from pathlib import Path

from rootlens_ai.code_context import analyze_code_context


class CodeContextTest(unittest.TestCase):
    def test_reads_bounded_excerpt_for_trace_frame(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            source_root = Path(temporary_directory)
            (source_root / "app.py").write_text(
                "first()\nsecond()\nthird()\nfourth()\n",
                encoding="utf-8",
            )

            result = analyze_code_context(
                [
                    {
                        "file": "app.py",
                        "line": 3,
                        "function": "run",
                        "trace_line": 2,
                    }
                ],
                source_root,
                context_lines=1,
            )

        self.assertEqual(result[0]["status"], "resolved")
        self.assertEqual(result[0]["source_reference"], "app.py")
        self.assertEqual(result[0]["location"], "lines:2-4")
        self.assertEqual(result[0]["code"], "2: second()\n3: third()\n4: fourth()")

    def test_rejects_frames_outside_approved_root(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            base = Path(temporary_directory)
            source_root = base / "project"
            source_root.mkdir()
            (base / "outside.py").write_text("secret()", encoding="utf-8")

            result = analyze_code_context(
                [
                    {
                        "file": "../outside.py",
                        "line": 1,
                        "function": "run",
                        "trace_line": 2,
                    }
                ],
                source_root,
            )

        self.assertEqual(result[0]["status"], "rejected")
        self.assertIsNone(result[0]["code"])

    def test_reports_missing_files_and_out_of_range_lines(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            source_root = Path(temporary_directory)
            (source_root / "app.py").write_text("only line\n", encoding="utf-8")

            result = analyze_code_context(
                [
                    {
                        "file": "missing.py",
                        "line": 1,
                        "function": None,
                        "trace_line": 2,
                    },
                    {
                        "file": "app.py",
                        "line": 3,
                        "function": None,
                        "trace_line": 3,
                    },
                ],
                source_root,
            )

        self.assertEqual(
            [item["status"] for item in result],
            ["unresolved", "unresolved"],
        )


if __name__ == "__main__":
    unittest.main()
