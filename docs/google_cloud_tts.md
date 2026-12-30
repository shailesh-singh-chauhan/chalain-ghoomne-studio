# Google Cloud Text-to-Speech

Google Cloud TTS is the preferred synthetic voice provider. Local espeak is retained only for explicit development/testing; it is not an automatic fallback.

## Voice defaults
- Language: Hindi (India), `hi-IN`
- Default voice: `hi-IN-Neural2-B` (male)
- Speaking rate: 1.02
- Output: LINEAR16 WAV, converted by FFmpeg to AAC in the final MP4
- Per-scene `tts_text` may override `voiceover` so spoken Devanagari can differ from Roman Hinglish captions.

## Setup
1. Enable the Cloud Text-to-Speech API in a Google Cloud project and enable billing.
2. Create a service account with least-privilege permissions to call Cloud TTS. Do not use Owner or Editor.
3. For local use, configure Application Default Credentials or set `GOOGLE_TTS_SERVICE_ACCOUNT_JSON` to the full service-account JSON contents.
4. Install `pip install -r requirements-tts-google.txt`.
5. Render with `TTS_PROVIDER=google python run.py render manifest.json output.mp4`.

For GitHub Actions, add a repository Actions secret named `GOOGLE_TTS_SERVICE_ACCOUNT_JSON` containing the full service-account JSON. Never commit the JSON key or print it in logs.

## Voice selection
Set `GOOGLE_TTS_VOICE` to another supported Hindi voice, for example `hi-IN-Neural2-A` or a supported `hi-IN-Wavenet-*` voice. Check Google's current voice catalogue and pricing before production.

## Quality rules
- Missing credentials must fail clearly; never silently switch back to espeak.
- Hindi Devanagari usually gives better Hindi pronunciation than Romanised Hindi. Use scene-level `tts_text` for spoken text while retaining Roman Hinglish captions.
- A creator-recorded voice track always takes precedence when provided.
