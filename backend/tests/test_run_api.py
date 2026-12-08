import hashlib
from io import BytesIO
import tempfile
import unittest

from docx import Document
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.v1.runs import create_runs_router
from persistence.database import create_session_factory
from persistence.models import Base
from persistence.run_repository import RunRepository
from storage.local_artifact_store import LocalArtifactStore


def build_docx_bytes() -> bytes:
    document = Document()
    document.add_paragraph("A valid manuscript fixture.")
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


class RunApiTests(unittest.TestCase):
    def setUp(self):
        session_factory, engine = create_session_factory("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(engine)
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repository = RunRepository(session_factory)
        self.repository.create_rule_profile(
            rule_set_id="apa7-v1",
            profile_key="apa7",
            display_name="APA 7",
            rules={"document": {"font": "Times New Roman", "font_size": 12}},
            source_url="https://apastyle.apa.org/",
        )
        app = FastAPI()
        app.include_router(
            create_runs_router(
                self.repository,
                artifact_store=LocalArtifactStore(self.temp_dir.name),
            )
        )
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.temp_dir.cleanup()

    def test_creates_a_docx_run_with_the_uploaded_source_hash(self):
        source = build_docx_bytes()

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
        self.assertEqual(response.json()["rule_snapshot_sha256"], hashlib.sha256(
            b'{"document":{"font":"Times New Roman","font_size":12}}'
        ).hexdigest())
        self.assertEqual(
            LocalArtifactStore(self.temp_dir.name).read(response.json()["source_object_key"]),
            source,
        )

        retrieved = self.client.get(f"/v1/runs/{response.json()['run_id']}")

        self.assertEqual(retrieved.status_code, 200)
        self.assertEqual(retrieved.json()["status"], "created")
        self.assertEqual(retrieved.json()["events"][0]["event_type"], "run_created")

    def test_rejects_an_unapproved_rule_profile(self):
        response = self.client.post(
            "/v1/runs",
            data={
                "journal_profile_id": "unknown",
                "rule_set_id": "unknown-v1",
                "article_type": "research",
                "submission_stage": "initial",
            },
            files={
                "file": (
                    "manuscript.docx",
                    build_docx_bytes(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_rejects_a_docx_filename_with_invalid_package_bytes(self):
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
                    b"not a docx package",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )

        self.assertEqual(response.status_code, 422)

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
                    build_docx_bytes(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_lists_the_reviewer_run_queue_with_a_bounded_limit(self):
        created = self.client.post(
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
                    build_docx_bytes(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )

        response = self.client.get("/v1/runs?limit=1")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["run_id"], created.json()["run_id"])
        self.assertNotIn("events", response.json()[0])
        self.assertNotIn("source_object_key", response.json()[0])
        self.assertNotIn("formatted_object_key", response.json()[0])


if __name__ == "__main__":
    unittest.main()
