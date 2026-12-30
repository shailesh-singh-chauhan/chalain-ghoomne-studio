import shutil, tempfile, unittest
from pathlib import Path
from agents.production import ProductionError, validate_manifest, render_reel
class ProductionTests(unittest.TestCase):
    def test_manifest_requires_rights(self):
        with tempfile.TemporaryDirectory() as tmp:
            asset=Path(tmp)/"frame.jpg"; asset.write_bytes(b"placeholder")
            with self.assertRaises(ProductionError): validate_manifest({"title":"Test","scenes":[{"asset_path":str(asset),"on_screen_text":"Hi","voiceover":"Hello"}]})
    def test_manifest_requires_creator_for_cc_by(self):
        with tempfile.TemporaryDirectory() as tmp:
            asset=Path(tmp)/"frame.jpg"; asset.write_bytes(b"placeholder")
            scene={"asset_path":str(asset),"on_screen_text":"Hi","voiceover":"Hello","rights_basis":"cc_by","source_url":"https://commons.wikimedia.org/file"}
            with self.assertRaises(ProductionError): validate_manifest({"title":"Test","scenes":[scene]})
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe") and (shutil.which("espeak") or shutil.which("espeak-ng")),"FFmpeg / espeak not installed")
    def test_render_produces_valid_vertical_mp4(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); image=root/"frame.jpg"; subprocess=__import__("subprocess")
            subprocess.run(["ffmpeg","-y","-f","lavfi","-i","color=c=blue:s=1080x1920:d=1","-frames:v","1",str(image)],check=True,capture_output=True)
            manifest={"title":"Render test","scenes":[{"asset_path":str(image),"rights_basis":"creator_owned","duration_seconds":1,"voiceover":"Namaste, yeh ek test hai.","on_screen_text":"Test frame"}]}
            report=render_reel(manifest,root/"render-test.mp4",tts_provider="espeak")
            self.assertEqual(report["width"],1080); self.assertEqual(report["height"],1920); self.assertTrue(report["playable_probe_passed"])
if __name__=="__main__": unittest.main()
