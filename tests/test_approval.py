import tempfile, unittest
from pathlib import Path
from agents.approval import ApprovalError, approve_content, build_approval_packet, export_manual_schedule_package, mark_manually_scheduled
from engine.store import StudioStore
class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.store=StudioStore(self.root/"studio.db"); self.content=self.store.add_content("Ajmer guide")
        for state in ("RESEARCHED","SCRIPTED","PRODUCED","QA_PASSED","AWAITING_APPROVAL"): self.store.transition_content(self.content["content_id"],state)
    def tearDown(self): self.tmp.cleanup()
    def test_approval_is_version_locked_and_manual_export_requires_approval(self):
        cid=self.content["content_id"]; video=self.root/"reel.mp4"; video.write_bytes(b"mp4-placeholder")
        research={"sources":[]}; draft={"voiceover_full":"Script","caption":"Caption","cta":"Follow","scenes":[]}
        render={"path":str(video),"playable_probe_passed":True,"width":1080,"height":1920,"video_codec":"h264","audio_codec":"aac"}
        qa={"passed":True,"status":"QA_PASSED"}
        packet=build_approval_packet(self.store.get_content(cid),research,draft,render,qa)
        self.assertEqual(packet["content_version"],1)
        with self.assertRaises(ApprovalError): approve_content(self.store,cid,2)
        approved=approve_content(self.store,cid,1); self.assertEqual(approved["status"],"APPROVED")
        package=export_manual_schedule_package(approved,draft,render,self.root/"schedule.json")
        self.assertFalse(package["auto_publish"])
        scheduled=mark_manually_scheduled(self.store,cid); self.assertEqual(scheduled["status"],"SCHEDULED")
    def test_approval_packet_rejects_failed_qa(self):
        with self.assertRaises(ApprovalError):
            build_approval_packet(self.store.get_content(self.content["content_id"]),{}, {}, {}, {"passed":False})
if __name__=="__main__": unittest.main()
