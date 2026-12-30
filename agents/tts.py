"""Speech synthesis providers for CHALAIN GHOOMNE.

Google Cloud TTS is the preferred synthetic voice. espeak is retained only
as an explicitly selected local development fallback.
"""
from __future__ import annotations
import json, os, shutil, subprocess
from pathlib import Path

class TTSError(RuntimeError):
    pass

def synthesize_espeak(text: str, output_path: str | Path, *, voice: str = "hi", speed: int = 145) -> Path:
    binary = shutil.which("espeak-ng") or shutil.which("espeak")
    if not binary: raise TTSError("No espeak/espeak-ng binary found")
    if not text.strip(): raise ValueError("TTS text cannot be empty")
    output = Path(output_path); output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([binary, "-v", voice, "-s", str(speed), "-w", str(output), text], check=True, capture_output=True, text=True)
    if not output.exists() or output.stat().st_size < 1000: raise TTSError("espeak did not produce a usable audio file")
    return output

def _google_client():
    try:
        from google.cloud import texttospeech
        from google.oauth2 import service_account
    except ImportError as exc:
        raise TTSError("Install requirements-tts-google.txt to use Google Cloud TTS") from exc
    secret = os.getenv("GOOGLE_TTS_SERVICE_ACCOUNT_JSON")
    credentials = None
    if secret:
        try:
            info = json.loads(secret)
            credentials = service_account.Credentials.from_service_account_info(info, scopes=["https://www.googleapis.com/auth/cloud-platform"])
        except (ValueError, TypeError, KeyError) as exc:
            raise TTSError("GOOGLE_TTS_SERVICE_ACCOUNT_JSON is not valid service-account JSON") from exc
    try: return texttospeech, texttospeech.TextToSpeechClient(credentials=credentials)
    except Exception as exc: raise TTSError(f"Could not initialise Google Cloud TTS credentials: {exc}") from exc

def synthesize_google(text: str, output_path: str | Path, *, language_code: str = "hi-IN", voice_name: str = "hi-IN-Neural2-B", speaking_rate: float = 1.02, pitch: float = 0.0) -> Path:
    if not text.strip(): raise ValueError("TTS text cannot be empty")
    texttospeech, client = _google_client()
    output = Path(output_path); output.parent.mkdir(parents=True, exist_ok=True)
    try:
        response = client.synthesize_speech(
            input=texttospeech.SynthesisInput(text=text),
            voice=texttospeech.VoiceSelectionParams(language_code=language_code, name=voice_name),
            audio_config=texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.LINEAR16, speaking_rate=speaking_rate, pitch=pitch, effects_profile_id=["small-bluetooth-speaker-class-device"]),
        )
        output.write_bytes(response.audio_content)
    except Exception as exc: raise TTSError(f"Google Cloud TTS synthesis failed: {exc}") from exc
    if not output.exists() or output.stat().st_size < 1000: raise TTSError("Google Cloud TTS returned an empty or unusable audio file")
    return output

def synthesize_speech(text: str, output_path: str | Path, *, provider: str | None = None, voice: str = "hi", google_voice: str = "hi-IN-Neural2-B") -> Path:
    selected = (provider or os.getenv("TTS_PROVIDER", "google")).strip().lower()
    if selected == "google": return synthesize_google(text, output_path, voice_name=google_voice)
    if selected == "espeak": return synthesize_espeak(text, output_path, voice=voice)
    raise TTSError(f"Unsupported TTS_PROVIDER: {selected}. Choose google or espeak.")
