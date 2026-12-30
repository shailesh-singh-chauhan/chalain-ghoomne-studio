import tempfile, unittest
from pathlib import Path
from agents.quality import quality_gate, validate_editorial
class QualityTests(unittest.TestCase):
    def test_factual_scene_must_preserve_source_ids(self):
        research={"editorial_ready":True,"sources":[{"source_id":"S1"}],"claims":[{"claim_id":"C1","source_ids":["S1"],"use_in_script":True}]}
        draft={"scenes":[{"voiceover":"Fact","on_screen_text":"Fact","claim_ids":["C1"],"source_ids":[]}],"source_manifest":[{"source_id":"S1"}]}
        result=validate_editorial(research,draft)
        self.assertFalse(result["passed"]); self.assertTrue(any("does not preserve" in item for item in result["blockers"]))
    def test_quality_gate_checks_render_sidecars(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); video=root/"reel.mp4"; video.write_bytes(b"x"*12000)
            subtitle=root/"reel.srt"; subtitle.write_text("1\n00:00:00,000 --> 00:00:01,000\nTravel\n",encoding="utf-8")
            (root/"reel.credits.json").write_text("[]",encoding="utf-8")
            research={"editorial_ready":True,"sources":[{"source_id":"S1"}],"claims":[{"claim_id":"C1","source_ids":["S1"],"use_in_script":True}]}
            draft={"scenes":[{"voiceover":"Verified fact","on_screen_text":"Verified fact","claim_ids":["C1"],"source_ids":["S1"]}],"source_manifest":[{"source_id":"S1"}]}
            report={"path":str(video),"subtitle_file":str(subtitle),"playable_probe_passed":True,"width":1080,"height":1920,"video_codec":"h264","audio_codec":"aac","frame_rate":"30/1"}
            result=quality_gate(research,draft,report)
            self.assertTrue(result["passed"]); self.assertEqual(result["status"],"QA_PASSED")
if __name__=="__main__": unittest.main()
