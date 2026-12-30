import tempfile
import unittest
from pathlib import Path
from engine.manager import StudioManager
from engine.store import StudioStore

class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = StudioStore(Path(self.temp.name) / "studio.db")
        self.content = self.store.add_content("Ajmer ke aas-paas weekend escapes")
        self.manager = StudioManager(self.store, max_retries=3)

    def tearDown(self): self.temp.cleanup()

    def test_idempotent_assignment(self):
        first = self.manager.assign(self.content["content_id"], "research", "topic_research", idempotency_key="research-v1")
        second = self.manager.assign(self.content["content_id"], "research", "topic_research", idempotency_key="research-v1")
        self.assertEqual(first["task_id"], second["task_id"])
        self.assertEqual(len(self.store.list_tasks()), 1)

    def test_retry_then_terminal_escalation(self):
        task = self.manager.assign(self.content["content_id"], "production", "render")
        for _ in range(2):
            task = self.manager.fail(task["task_id"], "temporary renderer error")
            self.assertEqual(task["status"], "RETRY_PENDING")
            task = self.manager.retry(task["task_id"])
            self.assertEqual(task["status"], "PENDING")
        task = self.manager.fail(task["task_id"], "renderer failed again")
        self.assertEqual(task["status"], "FAILED_FINAL")
        self.assertEqual(task["retry_count"], 3)

    def test_approval_is_version_specific(self):
        cid = self.content["content_id"]
        for status in ["RESEARCHED", "SCRIPTED", "PRODUCED", "QA_PASSED", "AWAITING_APPROVAL"]:
            self.store.transition_content(cid, status)
        with self.assertRaises(ValueError): self.store.transition_content(cid, "APPROVED", approved_version=2)
        self.store.transition_content(cid, "APPROVED", approved_version=1)
        self.store.transition_content(cid, "SCHEDULED")
        self.assertEqual(self.store.get_content(cid)["status"], "SCHEDULED")

    def test_revision_invalidates_approval(self):
        cid = self.content["content_id"]
        self.store.transition_content(cid, "RESEARCHED")
        self.store.transition_content(cid, "SCRIPTED")
        updated = self.store.revise_content(cid, "Revised travel story")
        self.assertEqual(updated["version"], 2)
        self.assertIsNone(updated["approved_version"])
        self.assertEqual(updated["status"], "SCRIPTED")

if __name__ == "__main__": unittest.main()
