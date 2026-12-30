# Agent contracts

All agents receive a content ID, task ID, current content version, explicit input references, and output schema. Agents do not publish, bypass QA, or alter another agent's completed output silently.

## Studio Manager
Owns workflow state, dependencies, retry limits, idempotency, escalation, and daily reporting. It cannot approve content.

## Research Agent
Returns a structured research brief with claims, source URLs, access date, confidence, and unresolved caveats. No unsupported prices, travel times, opening hours, or first-hand claims.

## Editorial Agent
Returns hook options, final spoken Hinglish script, scene-by-scene visual brief, on-screen text, CTA, caption, pronunciation notes, and claim-to-source mapping.

## Production Agent
Returns narration, asset manifest with license/source metadata, subtitle file, cover, render log, and final MP4 path plus validation report. Missing footage is a blocking error, never silently replaced by text cards.

## Quality Agent
Independently checks factual traceability, natural language, visual relevance/variety, audio, subtitle sync, licensing metadata, dimensions, duration, and actual MP4 playback. It returns PASS or FAIL with actionable defects.

## Growth & Revenue Agent
Consumes published platform metrics and produces experiments, audience insights, affiliate/partnership leads, and revenue reporting. It cannot invent conversions or earnings.

## Founder approval
Approval is bound to a content version and final render checksum. Any material script, audio, visual, caption, or render change invalidates approval and returns the item to QA and review.
