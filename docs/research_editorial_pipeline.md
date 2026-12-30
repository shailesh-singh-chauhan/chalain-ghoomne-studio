# Stage 3 — Research and Editorial Pipeline

## Purpose
Turn a travel topic into a source-backed research pack and then a structured Hinglish short-form draft. This stage is intentionally conservative: it does not invent facts, prices, routes, timings, first-person experiences or media rights.

## Research input contract
Use `templates/research/research_pack.example.json` as the input shape. Every source needs an ID, title, publisher and HTTP(S) URL. Every factual claim must reference one or more known source IDs. Claims marked `use_in_script: false` remain in the research record but are excluded from the script.

The current V1 validates supplied research; it does not yet perform web discovery or claim verification automatically. A valid URL is not proof that a claim is true. Research still needs human or future source-agent verification, especially for changing prices, opening hours, access rules and transport schedules.

## Editorial output
The editorial agent creates a spoken Hinglish hook and scene-by-scene voiceover, on-screen text, visual direction, claim/source mappings, source manifest, caption and CTA. The script is a structured draft, not approved publication. Production and Quality must still validate visuals, audio, subtitles, factual freshness and playback.

## Run locally
```bash
python run.py research templates/research/research_pack.example.json --output content/research/sample.json
python run.py script content/research/sample.json --output content/drafts/sample_reel.json --seconds 40
python -m unittest discover -s tests -v
```
Replace the example URL and claim with real, verified sources before using the sample. Never publish the example pack.
