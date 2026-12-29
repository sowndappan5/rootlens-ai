import unittest

from rootlens_ai.stack_trace_analyzer import analyze_stack_trace


class StackTraceAnalyzerTest(unittest.TestCase):
    def test_extracts_exception_and_frame(self):
        trace = (
            "Traceback (most recent call last):\n"
            '  File "app.py", line 12, in run\n'
            "    raise ValueError('bad input')\n"
            "ValueError: bad input"
        )

        result = analyze_stack_trace(trace)

        self.assertEqual(result["exception_type"], "ValueError")
        self.assertEqual(result["message"], "bad input")
        self.assertEqual(
            result["frames"],
            [
                {
                    "file": "app.py",
                    "line": 12,
                    "function": "run",
                    "trace_line": 2,
                }
            ],
        )
        self.assertEqual(result["trace_text"], trace)

    def test_keeps_frames_when_exception_line_is_missing(self):
        trace = 'Traceback (most recent call last):\n  File "app.py", line 12, in run'

        result = analyze_stack_trace(trace)

        self.assertIsNone(result["exception_type"])
        self.assertIsNone(result["message"])
        self.assertEqual(len(result["frames"]), 1)

    def test_retains_unrecognized_trace_without_inventing_details(self):
        trace = "Unrecognized failure details"

        result = analyze_stack_trace(trace)

        self.assertIsNone(result["exception_type"])
        self.assertIsNone(result["message"])
        self.assertEqual(result["frames"], [])
        self.assertEqual(result["trace_text"], trace)


if __name__ == "__main__":
    unittest.main()
