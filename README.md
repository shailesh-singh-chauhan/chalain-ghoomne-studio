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
Stage 1 foundation and Stage 2 Studio Manager are implemented. Stage 2 adds durable SQLite records, task assignment, idempotency keys, bounded retries, failure escalation, event history, and guarded workflow transitions. AI generation, media sourcing, rendering, publishing, notifications, and scheduled workflows are not yet enabled.

## Quick start
```bash
python -m unittest discover -s tests -v
python run.py status
python run.py add "Weekend escapes near Ajmer"
python run.py list
```

## Task operations
```bash
python run.py task <content_id> research topic_research --key <unique-job-key>
python run.py show <content_id>
python run.py fail <task_id> "source timed out"
python run.py retry <task_id>
python run.py complete <task_id> --output <artifact-reference>
```

## Workflow
`IDEA → RESEARCHED → SCRIPTED → PRODUCED → QA_PASSED → AWAITING_APPROVAL → APPROVED → SCHEDULED → PUBLISHED → ANALYSED`

Approval is version-specific. A content revision increments its version and clears prior approval. Scheduling is rejected unless the approved version equals the current version. No command in this stage publishes content.
