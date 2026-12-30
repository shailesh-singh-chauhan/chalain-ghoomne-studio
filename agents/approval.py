"""Version-locked founder approval and manual scheduling exports."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from engine.store import StudioStore
class ApprovalError(ValueError): pass
def build_approval_packet(content:dict[str,Any],research:dict[str,Any],draft:dict[str,Any],render_report:dict[str,Any],qa_report:dict[str,Any])->dict[str,Any]:
    if not content: raise ApprovalError("Content record not found")
    if content.get("status")!="AWAITING_APPROVAL": raise ApprovalError("Content must be in AWAITING_APPROVAL before creating the founder packet")
    if not qa_report.get("passed") or qa_report.get("status")!="QA_PASSED": raise ApprovalError("Only QA_PASSED content can enter founder approval")
    if not render_report.get("playable_probe_passed"): raise ApprovalError("Render report is not playback-validated")
    return {"packet_version":"1.0","content_id":content["content_id"],"content_version":content["version"],"title":content["title"],
      "status":"AWAITING_APPROVAL","approval_scope":"This approval applies only to this exact content version.",
      "script":draft.get("voiceover_full",""),"caption":draft.get("caption",""),"cta":draft.get("cta",""),
      "scene_plan":draft.get("scenes",[]),"research_sources":research.get("sources",[]),
      "render":{key:render_report.get(key) for key in ("path","width","height","video_codec","audio_codec","duration","size_bytes")},
      "qa":qa_report,"founder_decision_required":True,"publishing_enabled":False}
def approve_content(store:StudioStore,content_id:str,version:int)->dict[str,Any]:
    content=store.get_content(content_id)
    if not content: raise ApprovalError(f"Unknown content_id: {content_id}")
    if content["status"]!="AWAITING_APPROVAL": raise ApprovalError("Content is not awaiting approval")
    if content["version"]!=version: raise ApprovalError("Approval version does not match the current content version")
    return store.transition_content(content_id,"APPROVED",approved_version=version)
def request_revision(store:StudioStore,content_id:str)->dict[str,Any]:
    content=store.get_content(content_id)
    if not content or content["status"]!="AWAITING_APPROVAL": raise ApprovalError("Only content awaiting approval can be sent back for revision")
    return store.transition_content(content_id,"REVISION_REQUESTED")
def export_manual_schedule_package(content:dict[str,Any],draft:dict[str,Any],render_report:dict[str,Any],output_path:str|Path)->dict[str,Any]:
    if not content or content.get("status")!="APPROVED": raise ApprovalError("Manual scheduling export requires APPROVED content")
    if content.get("approved_version")!=content.get("version"): raise ApprovalError("Approved version is not the current content version")
    video_path=Path(render_report.get("path",""))
    if not video_path.is_file(): raise ApprovalError("Validated video file is missing")
    package={"package_version":"1.0","content_id":content["content_id"],"content_version":content["version"],
      "title":content["title"],"video_file":str(video_path.resolve()),"caption":draft.get("caption",""),
      "platforms":["Instagram Reels","YouTube Shorts"],"status":"READY_FOR_MANUAL_UPLOAD","auto_publish":False,
      "approval_verified":True,"checklist":["Upload the exact approved MP4","Paste the caption and hashtags",
      "Review cover/thumbnail and platform crop","Choose date/time in the native platform scheduler","Confirm publishing manually"]}
    target=Path(output_path); target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(package,indent=2,ensure_ascii=False),encoding="utf-8")
    return package
def mark_manually_scheduled(store:StudioStore,content_id:str)->dict[str,Any]:
    content=store.get_content(content_id)
    if not content or content.get("status")!="APPROVED": raise ApprovalError("Only approved content can be marked scheduled")
    return store.transition_content(content_id,"SCHEDULED")
