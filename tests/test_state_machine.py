import unittest
from engine.state_machine import ContentStatus, transition


class StateMachineTests(unittest.TestCase):
    def test_normal_progression(self):
        self.assertEqual(transition(ContentStatus.IDEA, ContentStatus.RESEARCHED), ContentStatus.RESEARCHED)
        self.assertEqual(transition(ContentStatus.QA_PASSED, ContentStatus.AWAITING_APPROVAL), ContentStatus.AWAITING_APPROVAL)

    def test_cannot_skip_approval(self):
        with self.assertRaises(ValueError):
            transition(ContentStatus.QA_PASSED, ContentStatus.SCHEDULED, approved_version=1, current_version=1)

    def test_scheduling_requires_current_version_approval(self):
        with self.assertRaises(ValueError):
            transition(ContentStatus.APPROVED, ContentStatus.SCHEDULED, approved_version=1, current_version=2)
        self.assertEqual(
            transition(ContentStatus.APPROVED, ContentStatus.SCHEDULED, approved_version=2, current_version=2),
            ContentStatus.SCHEDULED,
        )

    def test_invalid_transition_rejected(self):
        with self.assertRaises(ValueError):
            transition(ContentStatus.IDEA, ContentStatus.PUBLISHED)


if __name__ == "__main__":
    unittest.main()
