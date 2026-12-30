"""Guarded end-to-end content pipeline; never invents assets or approves content."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from agents.approval import build_approval_packet
from agents.editorial import create_reel_draft
from agents.production import render_reel
from agents.quality import quality_gate
from agents.research import build_research_pack
from engine.manager import StudioManager
from engine.store import StudioStore


def _write_json(path: Path, payload: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def run_pipeline(store: StudioStore, research_payload: dict[str, Any], *,
                 production_manifest_path: str | Path | None = None,
                 output_dir: str | Path = "output", target_seconds: int = 40,
                 tts_voice: str = "hi") -> dict[str, Any]:
    """Run all available stages and stop safely when human-supplied production inputs are absent."""
    research = build_research_pack(research_payload)
    title = f"{research['destination']}: {research['angle']}"
    content = store.add_content(title)
    cid = content["content_id"]
    root = Path(output_dir) / cid
    manager = StudioManager(store)

    task = manager.assign(cid, "research", "validate_research", idempotency_key=f"{cid}:v1:research")
    research_path = _write_json(root / "research.json", research)
    manager.complete(task["task_id"], str(research_path))
    store.transition_content(cid, "RESEARCHED")

    task = manager.assign(cid, "editorial", "create_script", idempotency_key=f"{cid}:v1:editorial")
    draft = create_reel_draft(research, target_seconds=target_seconds)
    draft_path = _write_json(root / "draft.json", draft)
    manager.complete(task["task_id"], str(draft_path))
    store.transition_content(cid, "SCRIPTED")

    result: dict[str, Any] = {
        "content_id": cid, "content_version": 1, "status": "SCRIPTED",
        "research_file": str(research_path), "draft_file": str(draft_path),
        "estimated_seconds": draft["estimated_seconds"],
        "duration_note": draft["duration_note"],
        "next_required_input": "A reviewed production manifest with real local media files, rights metadata and creator-recorded or supplied audio.",
        "publishing_enabled": False,
    }
    if not production_manifest_path:
        result["pipeline_status"] = "WAITING_FOR_PRODUCTION_MANIFEST"
        return result

    manifest_path = Path(production_manifest_path)
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Production manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if len(manifest.get("scenes", [])) != len(draft.get("scenes", [])):
        raise ValueError("Production manifest scene count must match the generated editorial draft; no scene will be silently dropped or padded.")

    task = manager.assign(cid, "production", "render_reel", idempotency_key=f"{cid}:v1:production")
    video_path = root / "reel.mp4"
    render_report = render_reel(manifest, video_path, tts_voice=tts_voice)
    render_path = _write_json(root / "render-report.json", render_report)
    manager.complete(task["task_id"], str(render_path))
    store.transition_content(cid, "PRODUCED")

    task = manager.assign(cid, "quality", "independent_qa", idempotency_key=f"{cid}:v1:qa")
    qa_report = quality_gate(research, draft, render_report)
    qa_path = _write_json(root / "qa-report.json", qa_report)
    manager.complete(task["task_id"], str(qa_path))
    if not qa_report["passed"]:
        store.transition_content(cid, "NEEDS_ATTENTION")
        result.update({"status": "NEEDS_ATTENTION", "pipeline_status": "QA_BLOCKED", "render_report": str(render_path), "qa_report": str(qa_path), "qa": qa_report})
        return result

    store.transition_content(cid, "QA_PASSED")
    store.transition_content(cid, "AWAITING_APPROVAL")
    packet = build_approval_packet(store.get_content(cid), research, draft, render_report, qa_report)
    packet_path = _write_json(root / "approval-packet.json", packet)
    result.update({"status": "AWAITING_APPROVAL", "pipeline_status": "READY_FOR_FOUNDER_REVIEW",
                   "render_report": str(render_path), "qa_report": str(qa_path),
                   "approval_packet": str(packet_path), "video_file": str(video_path),
                   "publishing_enabled": False})
    return result
