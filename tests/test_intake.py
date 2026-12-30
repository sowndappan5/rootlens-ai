import unittest

from rootlens_ai.intake import build_intake_node


class FakeModel:
    def __init__(self, response):
        self.response = response
        self.prompt = ""

    def with_structured_output(self, schema):
        return self

    def invoke(self, prompt):
        self.prompt = prompt
        return self.response


class IntakeTest(unittest.TestCase):
    def test_requests_missing_context_without_inventing_it(self):
        result = build_intake_node()(
            {
                "incident_description": "Checkout stopped accepting payments.",
                "incident_context": {},
            }
        )

        self.assertEqual(
            result["incident_context"]["summary"],
            "Checkout stopped accepting payments.",
        )
        self.assertEqual(
            result["intake_questions"],
            [
                "What functionality or operation failed?",
                "What did you expect to happen?",
                "What happened instead?",
            ],
        )
        self.assertIsNone(result["incident_context"]["environment"])

    def test_model_only_structures_supplied_description_and_explicit_values_win(self):
        model = FakeModel(
            {
                "summary": "Checkout payment failed.",
                "functionality_failed": "Payment checkout",
                "expected_behavior": "should complete",
                "actual_behavior": "database timeout",
                "environment": "production",
                "time_window_start": None,
                "time_window_end": None,
                "reproduction_steps": None,
            }
        )

        result = build_intake_node(model)(
            {
                "incident_description": (
                    "Payment checkout should complete but customer sees "
                    "database timeout in production."
                ),
                "incident_context": {
                    "actual_behavior": "Customer sees a timeout.",
                },
            }
        )

        self.assertEqual(
            result["incident_context"]["actual_behavior"],
            "Customer sees a timeout.",
        )
        self.assertEqual(result["intake_questions"], [])
        self.assertIn("Do not infer", model.prompt)

    def test_discards_model_fields_not_present_in_user_input(self):
        model = FakeModel(
            {
                "summary": "The database is down.",
                "functionality_failed": "Database service",
                "expected_behavior": "The database returns results",
                "actual_behavior": "The database is down",
                "environment": "production",
                "time_window_start": None,
                "time_window_end": None,
                "reproduction_steps": None,
            }
        )

        result = build_intake_node(model)(
            {
                "incident_description": "Checkout sometimes feels slow.",
                "incident_context": {},
            }
        )

        self.assertEqual(
            result["incident_context"]["summary"],
            "Checkout sometimes feels slow.",
        )
        self.assertIsNone(result["incident_context"]["functionality_failed"])
        self.assertIsNone(result["incident_context"]["environment"])
        self.assertEqual(len(result["intake_questions"]), 3)

    def test_requires_iso_format_for_supplied_time_bound(self):
        with self.assertRaisesRegex(ValueError, "must be an ISO-8601 datetime"):
            build_intake_node()(
                {
                    "incident_context": {
                        "time_window_start": "yesterday morning",
                    }
                }
            )

    def test_validates_incident_time_window(self):
        with self.assertRaisesRegex(ValueError, "must not be after"):
            build_intake_node()(
                {
                    "incident_context": {
                        "time_window_start": "2026-01-01T10:01:00Z",
                        "time_window_end": "2026-01-01T10:00:00Z",
                    }
                }
            )

    def test_requires_consistent_timezones_for_window_endpoints(self):
        with self.assertRaisesRegex(ValueError, "both include a timezone"):
            build_intake_node()(
                {
                    "incident_context": {
                        "time_window_start": "2026-01-01T10:00:00Z",
                        "time_window_end": "2026-01-01T10:01:00",
                    }
                }
            )


if __name__ == "__main__":
    unittest.main()
