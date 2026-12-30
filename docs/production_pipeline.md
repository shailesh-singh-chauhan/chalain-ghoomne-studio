# Stage 4 — Media, voice and vertical rendering

## What is implemented
- Wikimedia Commons search for image/video candidates with a basic free-license filter.
- Asset downloads retain source page, creator, license name and license URL in the selected asset record.
- Production manifest validation requires a declared rights basis; CC BY / CC BY-SA assets require creator attribution and source URL.
- Offline espeak/espeak-ng voice synthesis is a zero-cost fallback. Creator-recorded audio is preferred for natural Hinglish.
- FFmpeg builds 1080x1920 H.264 video at 30 fps, AAC audio and burned-in scene subtitles.
- Final ffprobe validation checks the actual output file and writes a credits JSON sidecar.

## Important licensing and quality rules
A Commons search result is only a candidate. Confirm that the asset page and license actually cover the intended reuse, especially commercial use and adaptations. Do not use assets with unclear, non-commercial-only or no-derivatives restrictions. Retain the source page, creator and license with the asset. Do not remove watermarks or use random search-engine image URLs.

Offline espeak voices are robotic and may pronounce Hinglish poorly. Use a creator-recorded voice track for the best result. The renderer fails when a scene has neither voiceover text nor recorded audio; it does not generate silent filler.

## Commands
```bash
python run.py media-search "Ajmer Ana Sagar lake" --type image --limit 10
python run.py media-download selected-asset.json media/ana-sagar.jpg
python run.py render path/to/production-manifest.json output/reel.mp4
```

The example manifest is documentation only. Replace all paths, text and license fields with real assets before rendering. Production output is an artifact and should not be committed to Git.
