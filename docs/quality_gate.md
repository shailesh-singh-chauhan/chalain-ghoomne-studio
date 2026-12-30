# Stage 5 — Independent quality gate

The quality agent is separate from the research, editorial and production functions. It blocks a content package when a factual scene loses its claim/source mapping, uses a claim that was not cleared, omits voiceover/on-screen text, or has an incomplete source manifest.

The render gate checks that the report indicates a successful ffprobe check, the file exists, dimensions are 1080x1920, codecs are H.264/AAC, and subtitle and credit sidecars exist. It flags non-30fps output as a warning.

The gate does not replace human review. It cannot establish that a source is truthful, that a creator's license interpretation is legally correct, that footage matches the narration, or that the Hindi delivery sounds natural. Those checks remain human/visual review responsibilities.

Run:
```bash
python run.py render path/to/manifest.json output/reel.mp4 --report output/reel.render.json
python run.py qa content/research/topic.json content/drafts/topic.json output/reel.render.json
```
A passing result reports `QA_PASSED`; a blocker reports `NEEDS_ATTENTION`. The command exits with status 2 when the gate fails.
