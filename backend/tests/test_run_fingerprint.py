import unittest

from domain.run_fingerprint import create_run_fingerprint


class RunFingerprintTests(unittest.TestCase):
    def test_rule_set_revision_changes_the_fingerprint(self):
        first = create_run_fingerprint(
            source_bytes=b"same manuscript",
            rule_set_id="plos-one-v1",
            author_options={"article_type": "research", "submission_stage": "revision"},
            pipeline_version="pilot-1",
        )
        second = create_run_fingerprint(
            source_bytes=b"same manuscript",
            rule_set_id="plos-one-v2",
            author_options={"article_type": "research", "submission_stage": "revision"},
            pipeline_version="pilot-1",
        )

        self.assertNotEqual(first, second)

    def test_equivalent_author_options_have_a_stable_fingerprint(self):
        first = create_run_fingerprint(
            source_bytes=b"same manuscript",
            rule_set_id="apa7-v1",
            author_options={"article_type": "research", "submission_stage": "initial"},
            pipeline_version="pilot-1",
        )
        second = create_run_fingerprint(
            source_bytes=b"same manuscript",
            rule_set_id="apa7-v1",
            author_options={"submission_stage": "initial", "article_type": "research"},
            pipeline_version="pilot-1",
        )

        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
