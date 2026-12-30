# CHALAIN GHOOMNE — AI Travel Content Studio

A human-approved, modular content production system for travel Reels and Shorts.

## V1 operating rules
- Fresh repository; do not reuse `Ig_test`.
- Every content item requires explicit founder approval before scheduling/publishing.
- Hybrid creator identity: creator voice, occasional face, and faceless travel content.
- First production target: vertical Reels / Shorts.
- Primary language: conversational Hindi/Hinglish.
- No paid AI/API dependency is assumed. Integrations must be optional and budget-aware.
- Never report a render as complete until the output file is validated and playable.

## Current scope
Stages 1–3 provide the workflow foundation, durable Studio Manager, source-backed research validation and structured Hinglish editorial drafts. Stage 4 adds Wikimedia Commons candidate discovery, asset download with licensing metadata, Google Cloud TTS (Hindi Neural2) with explicit espeak-only development fallback, FFmpeg vertical rendering and ffprobe validation. Stage 5 adds independent editorial traceability and technical render QA. Stage 6 adds version-locked founder approval packets and manual scheduling exports. Commons results still require human license review; the renderer does not auto-clear media rights. Natural creator-recorded audio is preferred over robotic offline TTS.

## Quick start
```bash
python -m unittest discover -s tests -v
python run.py status
python run.py add "Weekend escapes near Ajmer"
python run.py list
```

## Research and editorial
```bash
python run.py research path/to/research-input.json --output content/research/topic.json
python run.py script content/research/topic.json --output content/drafts/topic-reel.json --seconds 40
```
Every factual claim must map to a source ID. A valid URL is not proof of a claim.

## Media, render and QA
```bash
python run.py media-search "Ajmer Ana Sagar lake" --type image --limit 10
python run.py media-download selected-asset.json media/ana-sagar.jpg
python run.py render path/to/production-manifest.json output/reel.mp4 --report output/reel.render.json
python run.py qa content/research/topic.json content/drafts/topic.json output/reel.render.json
```

## Founder approval and scheduling
```bash
python run.py approval-packet <content_id> research.json draft.json render-report.json qa-report.json output/approval.json
python run.py approve <content_id> --version 1
python run.py schedule-export <content_id> draft.json render-report.json output/schedule-package.json
python run.py mark-scheduled <content_id>
```
The schedule export is a manual handoff for Instagram Reels and YouTube Shorts. It never publishes or schedules content automatically.

## Workflow
`IDEA → RESEARCHED → SCRIPTED → PRODUCED → QA_PASSED → AWAITING_APPROVAL → APPROVED → SCHEDULED → PUBLISHED → ANALYSED`

Approval is version-specific. A content revision increments its version and clears prior approval. No stage in this repository publishes content automatically.

## End-to-end pipeline (Stage 7)
```bash
python run.py pipeline path/to/research-input.json --output-dir output --seconds 40
```
This creates a content record, validates and saves the research pack, writes the Hinglish draft, and records task/event history. Without `--manifest`, it deliberately stops at `SCRIPTED` and reports that reviewed media/audio inputs are still required. To continue through rendering and QA, pass `--manifest path/to/production-manifest.json`. The manifest must contain one real, existing, rights-documented asset per editorial scene; mismatched scene counts are rejected. A successful run creates a founder approval packet but never approves or publishes content.


## Voice synthesis
Google Cloud Text-to-Speech is the default synthetic voice provider. See [Google Cloud TTS setup](docs/google_cloud_tts.md). Install the optional dependency with `pip install -r requirements-tts-google.txt` and configure Application Default Credentials or the `GOOGLE_TTS_SERVICE_ACCOUNT_JSON` environment variable. The renderer fails clearly when Google credentials are missing; it never silently falls back to espeak. Supply recorded `audio_path` per scene to use the creator's own voice instead.
