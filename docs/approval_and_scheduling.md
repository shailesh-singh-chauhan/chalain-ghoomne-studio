# Stage 6 — Founder approval and manual scheduling

A content item can enter the founder approval inbox only after its workflow status is `AWAITING_APPROVAL`, the render has passed playback validation, and the independent QA report says `QA_PASSED`. The approval packet captures the current content version, script, caption, scenes, sources, render report and QA report.

Approval is version-locked. The CLI requires an explicit version number; a stale version is rejected. Any later content revision clears the prior approval.

After approval, `schedule-export` creates a platform handoff package for Instagram Reels and YouTube Shorts. It contains the exact MP4 path, caption and manual upload checklist. It does not post or schedule anything. Use Meta Business Suite or YouTube Studio yourself, then run `mark-scheduled` to record the manual action.

Commands:
```bash
python run.py approval-packet <content_id> research.json draft.json render-report.json qa-report.json output/approval.json
python run.py approve <content_id> --version 1
python run.py schedule-export <content_id> draft.json render-report.json output/schedule-package.json
python run.py mark-scheduled <content_id>
```

No external notification or auto-publishing integration is enabled in this stage. The packet is the approval record; platform credentials are not stored in the repository.
