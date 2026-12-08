import unittest

from domain.run_state import InvalidRunTransition, RunStatus, transition


class RunStateTests(unittest.TestCase):
    def test_verified_run_can_be_published(self):
        self.assertEqual(
            transition(RunStatus.VERIFIED, RunStatus.PUBLISHED),
            RunStatus.PUBLISHED,
        )

    def test_running_run_cannot_be_published_before_verification(self):
        with self.assertRaises(InvalidRunTransition):
            transition(RunStatus.RUNNING, RunStatus.PUBLISHED)

    def test_terminal_run_cannot_restart(self):
        with self.assertRaises(InvalidRunTransition):
            transition(RunStatus.FAILED, RunStatus.QUEUED)


if __name__ == "__main__":
    unittest.main()
