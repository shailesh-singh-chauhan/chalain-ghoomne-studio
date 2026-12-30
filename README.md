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
Stage 1 foundation: data contracts, workflow state machine, configuration, agent contracts, and tests. No AI generation, media sourcing, rendering, publishing, or scheduled workflows are enabled yet.

## Quick start
```bash
python -m unittest discover -s tests -v
python run.py status
```

## Workflow
`IDEA → RESEARCHED → SCRIPTED → PRODUCED → QA_PASSED → AWAITING_APPROVAL → APPROVED → SCHEDULED → PUBLISHED → ANALYSED`

Failure and revision states are explicit. Approval is version-specific. Any material content change invalidates prior approval.
