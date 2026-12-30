"""Optional no-cost offline speech synthesis using system espeak."""
from __future__ import annotations
import shutil, subprocess
from pathlib import Path
def synthesize_espeak(text: str, output_path: str | Path, *, voice: str = "hi", speed: int = 145) -> Path:
    binary=shutil.which("espeak-ng") or shutil.which("espeak")
    if not binary: raise RuntimeError("No espeak/espeak-ng binary found; provide a recorded audio_path instead")
    if not text.strip(): raise ValueError("TTS text cannot be empty")
    output=Path(output_path); output.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([binary,"-v",voice,"-s",str(speed),"-w",str(output),text],check=True,capture_output=True,text=True)
    if not output.exists() or output.stat().st_size<1000: raise RuntimeError("TTS did not produce a usable audio file")
    return output
