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
Stages 1–3 provide the workflow foundation, durable Studio Manager, source-backed research validation and structured Hinglish editorial drafts. Stage 4 adds Wikimedia Commons candidate discovery, asset download with licensing metadata, offline espeak fallback, FFmpeg vertical rendering and ffprobe validation. Stage 5 adds independent editorial traceability and technical render QA. Commons results still require human license review; the renderer does not auto-clear media rights. Natural creator-recorded audio is preferred over robotic offline TTS.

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
Use creator-owned assets or review the source page and license before use. CC BY / CC BY-SA assets require attribution. Render output and credits are written outside Git by default.

## Workflow
`IDEA → RESEARCHED → SCRIPTED → PRODUCED → QA_PASSED → AWAITING_APPROVAL → APPROVED → SCHEDULED → PUBLISHED → ANALYSED`

Approval is version-specific. A content revision increments its version and clears prior approval. Scheduling is rejected unless the approved version equals the current version. No stage in this repository publishes content automatically.
