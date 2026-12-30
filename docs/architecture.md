# Architecture — V1 foundation

## Runtime model
GitHub Actions will run finite jobs; there is no always-on manager process. The orchestrator is a Python command invoked by scheduled or event-triggered workflows. SQLite is the initial state store; JSON files are portable content/task interchange records. Git stores source code and small configuration only, not generated video binaries.

## Components
- Orchestrator: schedules work and validates dependencies.
- Task manager: persists task status, attempts, outputs, and errors.
- State machine: enforces valid transitions.
- Agent adapters: isolate providers and allow local/manual fallbacks.
- Quality gate: blocks downstream transitions on failure.
- Approval gate: requires founder action for the exact current version.

## Safety and reliability
- Maximum three attempts per task by default.
- Per-stage timeout and structured logs.
- Idempotency key: content ID + version + stage.
- No publishing before explicit approval.
- No secrets in repository; use GitHub Secrets only when an integration is introduced.
- No paid API assumption; provider adapters must be optional.
