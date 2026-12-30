import io
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from rootlens_ai.web import _PROJECTS, app


class WebTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_serves_frontend_and_health(self):
        page = self.client.get("/")
        health = self.client.get("/api/health")

        self.assertEqual(page.status_code, 200)
        self.assertIn("RootLens AI", page.text)
        self.assertIn("Connect your project", page.text)
        self.assertIn("Configure evidence sources", page.text)
        self.assertIn("Production application crashed?", page.text)
        self.assertEqual(health.json(), {"status": "ok"})

    def test_runs_deterministic_investigation_without_model(self):
        report = {"status": "evidence_only", "observed_facts": []}
        with patch(
            "rootlens_ai.web.analyze_incident",
            return_value={"report": report},
        ) as analyze:
            response = self.client.post(
                "/api/investigations",
                json={
                    "functionality_failed": "Checkout",
                    "expected_behavior": "Payment succeeds",
                    "actual_behavior": "Request timed out",
                    "log_text": "ERROR request timed out",
                },
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "evidence_only")
        self.assertEqual(body["observed_facts"], [])
        self.assertEqual(body["project_connection"]["type"], "none")
        self.assertEqual(body["evidence_sources_used"], ["application_log"])
        self.assertIsNone(analyze.call_args.kwargs["supervisor_model"])
        self.assertEqual(
            analyze.call_args.kwargs["incident_context"]["functionality_failed"],
            "Checkout",
        )
        self.assertEqual(
            analyze.call_args.kwargs["log_source_reference"],
            "application log",
        )
        self.assertEqual(analyze.call_args.kwargs["incident_context"]["environment"], None)

    def test_passes_uploaded_project_to_opted_in_code_context(self):
        project_id = self._upload_project()
        model = object()
        report = {"status": "evidence_only"}
        try:
            with (
                patch("rootlens_ai.web._create_model", return_value=model),
                patch(
                    "rootlens_ai.web.analyze_incident",
                    return_value={"report": report},
                ) as analyze,
            ):
                response = self.client.post(
                    "/api/investigations",
                    json={
                        "incident_description": "Checkout crashed.",
                        "log_text": "ERROR checkout crashed",
                        "environment": "production",
                        "project_id": project_id,
                        "available_sources": ["code"],
                        "use_ai": True,
                    },
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                analyze.call_args.kwargs["available_sources"],
                ["code"],
            )
            self.assertTrue(
                (
                    Path(analyze.call_args.kwargs["source_root"])
                    / "src"
                    / "app.py"
                ).is_file()
            )
            self.assertEqual(
                analyze.call_args.kwargs["incident_context"]["environment"],
                "production",
            )
        finally:
            _PROJECTS.pop(project_id).cleanup()

    def test_rejects_unsafe_project_zip_paths(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as project_zip:
            project_zip.writestr("../outside.py", "pass")

        response = self.client.post(
            "/api/projects/upload",
            files={"file": ("project.zip", archive.getvalue(), "application/zip")},
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn("unsafe path", response.json()["detail"])

    def test_requires_an_uploaded_project_for_code_context(self):
        response = self.client.post(
            "/api/investigations",
            json={
                "incident_description": "Checkout crashed.",
                "log_text": "ERROR checkout crashed",
                "available_sources": ["code"],
            },
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn("Upload a project ZIP", response.json()["detail"])

    def test_uploads_project_zip_to_session_storage(self):
        project_id = self._upload_project()
        try:
            project_root = _PROJECTS[project_id].name
            self.assertTrue(
                (Path(project_root) / "checkout" / "src" / "app.py").is_file()
            )
            self.assertEqual(
                self.client.get(f"/api/projects/{project_id}").json(),
                {"status": "available"},
            )
        finally:
            _PROJECTS.pop(project_id).cleanup()
        self.assertEqual(
            self.client.get(f"/api/projects/{project_id}").status_code,
            404,
        )

    def _upload_project(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as project_zip:
            project_zip.writestr("checkout/", "")
            project_zip.writestr(
                "checkout/src/app.py",
                "def checkout():\n    return 'ok'\n",
            )
        response = self.client.post(
            "/api/projects/upload",
            files={"file": ("checkout.zip", archive.getvalue(), "application/zip")},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["project_name"], "checkout")
        self.assertEqual(response.json()["file_count"], 1)
        return response.json()["project_id"]

    def test_external_model_is_only_created_after_explicit_opt_in(self):
        model = object()
        report = {"status": "evidence_only"}
        with (
            patch("rootlens_ai.web._create_model", return_value=model) as create,
            patch(
                "rootlens_ai.web.analyze_incident",
                return_value={"report": report},
            ) as analyze,
        ):
            response = self.client.post(
                "/api/investigations",
                json={
                    "incident_description": "Checkout failed.",
                    "log_text": "ERROR checkout failed",
                    "use_ai": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        create.assert_called_once_with()
        self.assertIs(analyze.call_args.kwargs["supervisor_model"], model)

    def test_rejects_empty_investigation(self):
        response = self.client.post("/api/investigations", json={})

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
