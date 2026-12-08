import unittest

from persistence.database import create_session_factory
from persistence.models import Base
from persistence.run_repository import RunRepository
from rules.approved_profiles import bootstrap_approved_profiles


class RunRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.session_factory, engine = create_session_factory("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(engine)
        self.repository = RunRepository(self.session_factory)

    def test_approved_rule_profile_has_an_immutable_content_hash(self):
        rules = {"document": {"font": "Times New Roman", "font_size": 12}}
        profile = self.repository.create_rule_profile(
            rule_set_id="apa7-v1",
            profile_key="apa7",
            display_name="APA 7",
            rules=rules,
            source_url="https://apastyle.apa.org/",
        )

        resolved = self.repository.get_approved_rule_profile("apa7-v1")

        self.assertEqual(resolved.rule_set_id, "apa7-v1")
        self.assertEqual(resolved.rules, rules)
        self.assertEqual(profile.rules_sha256, resolved.rules_sha256)
        self.assertEqual(len(resolved.rules_sha256), 64)

    def test_transition_persists_run_status_and_ordered_event(self):
        self.repository.create_run(
            run_id="run_001",
            journal_profile_id="apa7",
            source_sha256="source-hash",
            rule_set_id="apa7-v1",
            article_type="research",
            submission_stage="initial",
            source_object_key="sources/run_001/manuscript.docx",
            source_byte_size=42,
            rule_snapshot_sha256="rule-snapshot-hash",
        )

        run = self.repository.transition(
            run_id="run_001",
            target_status="queued",
            stage="intake",
            event_type="run_queued",
        )

        self.assertEqual(run.status, "queued")
        events = self.repository.list_events("run_001")
        self.assertEqual(len(events), 2)
        self.assertEqual([event.sequence for event in events], [1, 2])
        self.assertEqual(
            [event.event_type for event in events],
            ["run_created", "run_queued"],
        )

    def test_create_run_persists_submission_context(self):
        run = self.repository.create_run(
            run_id="run_002",
            journal_profile_id="plos-one",
            source_sha256="source-hash",
            rule_set_id="plos-one-v1",
            article_type="systematic-review",
            submission_stage="revision",
            source_object_key="sources/run_002/manuscript.docx",
            source_byte_size=64,
            rule_snapshot_sha256="rule-snapshot-hash",
        )

        self.assertEqual(run.article_type, "systematic-review")
        self.assertEqual(run.submission_stage, "revision")

    def test_list_runs_is_newest_first_and_can_filter_status(self):
        for run_id in ("run_001", "run_002"):
            self.repository.create_run(
                run_id=run_id,
                journal_profile_id="apa7",
                source_sha256=f"source-{run_id}",
                rule_set_id="apa7-v1",
                article_type="research",
                submission_stage="initial",
                source_object_key=f"sources/{run_id}/manuscript.docx",
                source_byte_size=42,
                rule_snapshot_sha256="rule-snapshot-hash",
            )
        self.repository.transition(
            run_id="run_002",
            target_status="queued",
            stage="dispatch",
            event_type="run_queued",
        )

        all_runs = self.repository.list_runs()
        queued_runs = self.repository.list_runs(status="queued")

        self.assertEqual([run.run_id for run in all_runs], ["run_002", "run_001"])
        self.assertEqual([run.run_id for run in queued_runs], ["run_002"])

    def test_bootstrap_seeds_each_supported_builtin_profile(self):
        bootstrap_approved_profiles(self.repository)

        profiles = self.repository.list_approved_rule_profiles()

        self.assertEqual(
            [(profile.profile_key, profile.display_name) for profile in profiles],
            [
                ("apa7", "APA 7th Edition"),
                ("chicago", "Chicago 17th Edition"),
                ("ieee", "IEEE"),
                ("springer", "Springer"),
                ("vancouver", "Vancouver"),
            ],
        )
        self.assertTrue(all(len(profile.rules_sha256) == 64 for profile in profiles))


if __name__ == "__main__":
    unittest.main()
