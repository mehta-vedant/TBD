import hashlib
from io import BytesIO
import tempfile
import unittest

from docx import Document
from fastapi.testclient import TestClient

from main_v1 import create_app


def build_docx_bytes() -> bytes:
    document = Document()
    document.add_paragraph("A valid platform app fixture.")
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


class PlatformAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.client_context = TestClient(
            create_app(
                database_url="sqlite+pysqlite:///:memory:",
                auto_create_schema=True,
                artifact_storage_dir=self.temp_dir.name,
            )
        )
        self.client = self.client_context.__enter__()

    def tearDown(self):
        self.client_context.__exit__(None, None, None)
        self.temp_dir.cleanup()

    def test_health_and_run_intake_are_available_from_the_platform_app(self):
        health = self.client.get("/health")
        source = build_docx_bytes()
        run = self.client.post(
            "/v1/runs",
            data={
                "journal_profile_id": "apa7",
                "rule_set_id": "apa7-v1",
                "article_type": "research",
                "submission_stage": "initial",
            },
            files={
                "file": (
                    "manuscript.docx",
                    source,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )

        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["service"], "agent-paperpal-platform-core")
        self.assertEqual(run.status_code, 201)
        self.assertEqual(run.json()["source_sha256"], hashlib.sha256(source).hexdigest())


if __name__ == "__main__":
    unittest.main()
