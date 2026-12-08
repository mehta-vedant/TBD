import hashlib
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.v1.runs import create_runs_router
from persistence.database import create_session_factory
from persistence.models import Base
from persistence.run_repository import RunRepository


class RunApiTests(unittest.TestCase):
    def setUp(self):
        session_factory, engine = create_session_factory("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(engine)
        app = FastAPI()
        app.include_router(create_runs_router(RunRepository(session_factory)))
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def test_creates_a_docx_run_with_the_uploaded_source_hash(self):
        source = b"docx fixture bytes"

        response = self.client.post(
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

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "created")
        self.assertEqual(response.json()["journal_profile_id"], "apa7")
        self.assertEqual(response.json()["source_sha256"], hashlib.sha256(source).hexdigest())

        retrieved = self.client.get(f"/v1/runs/{response.json()['run_id']}")

        self.assertEqual(retrieved.status_code, 200)
        self.assertEqual(retrieved.json()["status"], "created")
        self.assertEqual(retrieved.json()["events"][0]["event_type"], "run_created")

    def test_rejects_a_non_docx_upload(self):
        response = self.client.post(
            "/v1/runs",
            data={
                "journal_profile_id": "apa7",
                "rule_set_id": "apa7-v1",
                "article_type": "research",
                "submission_stage": "initial",
            },
            files={"file": ("manuscript.pdf", b"not a docx", "application/pdf")},
        )

        self.assertEqual(response.status_code, 415)

    def test_rejects_blank_submission_context(self):
        response = self.client.post(
            "/v1/runs",
            data={
                "journal_profile_id": "apa7",
                "rule_set_id": "apa7-v1",
                "article_type": " ",
                "submission_stage": "initial",
            },
            files={
                "file": (
                    "manuscript.docx",
                    b"docx fixture bytes",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
