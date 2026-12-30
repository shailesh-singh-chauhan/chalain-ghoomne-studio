# Stage 2 — Studio Manager operations

## Purpose
The Studio Manager is the control plane for finite jobs. It persists work in SQLite, prevents duplicate task creation when a stable idempotency key is supplied, records an append-only event trail, and applies a bounded retry policy.

## Local commands
- `python run.py status` — queue summary.
- `python run.py add "Idea title"` — create a content record.
- `python run.py list` — list records; optionally add `--status IDEA`.
- `python run.py show <content_id>` — inspect content, assigned tasks, and event history.
- `python run.py task <content_id> <agent> <task_type> --key <stable-key>` — assign idempotently.
- `python run.py fail <task_id> "reason"` — record failure; up to three attempts.
- `python run.py retry <task_id>` — return a retryable task to PENDING.
- `python run.py complete <task_id>` — record success.
- `python run.py transition <content_id> <STATUS>` — request a guarded content transition.

## Safety properties
1. Task creation with the same idempotency key returns the original task.
2. Failure attempts are counted; the third failure becomes FAILED_FINAL and needs human attention.
3. Scheduling requires approval for the exact current content version.
4. Revising a script increments the version and invalidates earlier approval.
5. The event log captures content creation, transitions, task creation, retries, and completion/failure outcomes.
6. This stage does not run AI agents, trigger GitHub Actions, publish to social platforms, or send messages.

## Database
The default database is `data/studio.db`. SQLite files are ignored by Git and should remain local/runtime data, not source control.
