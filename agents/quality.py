"""Independent factual-traceability and technical-output quality gates."""
from __future__ import annotations
from pathlib import Path
from typing import Any
FIRST_PERSON_FLAGS=("i visited","i went","maine personally","main gaya tha","hum gaye the")
def validate_editorial(research:dict[str,Any],draft:dict[str,Any])->dict[str,Any]:
    blockers=[]; warnings=[]
    if not research.get("editorial_ready"): blockers.append("Research pack is not marked editorial_ready")
    sources={item.get("source_id") for item in research.get("sources",[])}
    claims={item.get("claim_id"):item for item in research.get("claims",[])}
    for index,scene in enumerate(draft.get("scenes",[]),1):
        if not scene.get("voiceover","").strip(): blockers.append(f"Scene {index} has no voiceover")
        if not scene.get("on_screen_text","").strip(): blockers.append(f"Scene {index} has no on-screen text")
        if len(scene.get("on_screen_text",""))>100: warnings.append(f"Scene {index} on-screen text may be too long for mobile")
        for claim_id in scene.get("claim_ids",[]):
            claim=claims.get(claim_id)
            if not claim:
                blockers.append(f"Scene {index} references unknown claim {claim_id}"); continue
            if not claim.get("use_in_script"): blockers.append(f"Scene {index} uses claim {claim_id} that is not cleared for script use")
            scene_sources=set(scene.get("source_ids",[])); required=set(claim.get("source_ids",[]))
            if not required or not required.issubset(sources): blockers.append(f"Claim {claim_id} has missing source references")
            if not required.issubset(scene_sources): blockers.append(f"Scene {index} does not preserve all source IDs for claim {claim_id}")
        text=scene.get("voiceover","").lower()
        if any(flag in text for flag in FIRST_PERSON_FLAGS): warnings.append(f"Scene {index} uses first-person travel language; verify it is the creator's real experience")
    manifest_ids={item.get("source_id") for item in draft.get("source_manifest",[])}
    referenced={sid for scene in draft.get("scenes",[]) for sid in scene.get("source_ids",[])}
    if not referenced.issubset(manifest_ids): blockers.append("Editorial source manifest is incomplete")
    if not draft.get("scenes"): blockers.append("Draft contains no scenes")
    return {"passed":not blockers,"blockers":blockers,"warnings":warnings,"scene_count":len(draft.get("scenes",[])),"source_count":len(manifest_ids)}
def validate_render_bundle(report:dict[str,Any])->dict[str,Any]:
    blockers=[]; warnings=[]
    if not report.get("playable_probe_passed"): blockers.append("Render did not pass playback probe")
    if report.get("width")!=1080 or report.get("height")!=1920: blockers.append("Render dimensions are not 1080x1920")
    if report.get("video_codec")!="h264" or report.get("audio_codec")!="aac": blockers.append("Render codecs do not match H.264/AAC delivery requirements")
    output=Path(report.get("path",""))
    if not output.is_file() or output.stat().st_size<10000: blockers.append("Rendered MP4 is missing or too small")
    subtitle=Path(report.get("subtitle_file",""))
    if not subtitle.is_file() or not subtitle.read_text(encoding="utf-8").strip(): blockers.append("Subtitle sidecar is missing or empty")
    credits=output.parent/f"{output.stem}.credits.json" if str(output) else Path("__missing__")
    if not credits.is_file(): blockers.append("Source-credit sidecar is missing")
    if report.get("frame_rate") not in {"30/1","30/1.0"}: warnings.append(f"Reported frame rate is {report.get('frame_rate')}; expected 30 fps")
    return {"passed":not blockers,"blockers":blockers,"warnings":warnings,"file_size_bytes":output.stat().st_size if output.is_file() else 0}
def quality_gate(research:dict[str,Any],draft:dict[str,Any],render_report:dict[str,Any])->dict[str,Any]:
    editorial=validate_editorial(research,draft); render=validate_render_bundle(render_report)
    blockers=editorial["blockers"]+render["blockers"]; warnings=editorial["warnings"]+render["warnings"]
    return {"passed":not blockers,"status":"QA_PASSED" if not blockers else "NEEDS_ATTENTION","blockers":blockers,"warnings":warnings,"editorial":editorial,"render":render}
