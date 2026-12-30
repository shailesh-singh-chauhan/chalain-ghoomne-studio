import tempfile
import unittest
from pathlib import Path
from engine.pipeline import run_pipeline
from engine.store import StudioStore

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = StudioStore(self.root / "studio.db")
        self.research = {
            "topic": "Ajmer weekend guide", "destination": "Ajmer",
            "angle": "A practical weekend guide for first-time visitors",
            "sources": [{"source_id": "S1", "title": "Ajmer tourism", "publisher": "Rajasthan Tourism",
                         "url": "https://tourism.rajasthan.gov.in/", "accessed_on": "2026-12-30"}],
            "claims": [{"claim_id": "C1", "text": "Ajmer is a destination in Rajasthan.",
                        "source_ids": ["S1"], "confidence": "high", "use_in_script": True}],
        }

    def tearDown(self):
        self.tmp.cleanup()

    def test_pipeline_stops_at_scripted_without_manifest(self):
        result = run_pipeline(self.store, self.research, output_dir=self.root / "out")
        self.assertEqual(result["pipeline_status"], "WAITING_FOR_PRODUCTION_MANIFEST")
        self.assertEqual(self.store.get_content(result["content_id"])["status"], "SCRIPTED")
        self.assertTrue(Path(result["research_file"]).is_file())
        self.assertTrue(Path(result["draft_file"]).is_file())
        self.assertFalse(result["publishing_enabled"])

    def test_pipeline_rejects_manifest_with_wrong_scene_count(self):
        run_pipeline(self.store, self.research, output_dir=self.root / "out")
        manifest = self.root / "manifest.json"
        manifest.write_text('{"title":"Ajmer","scenes":[]}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "scene count must match"):
            run_pipeline(self.store, self.research, production_manifest_path=manifest, output_dir=self.root / "out2")

if __name__ == "__main__":
    unittest.main()
