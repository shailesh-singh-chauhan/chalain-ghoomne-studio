"""FFmpeg-based vertical Reel renderer with source and license manifest checks."""
from __future__ import annotations
import json, shutil, subprocess
from pathlib import Path
from typing import Any
from agents.tts import synthesize_speech
ALLOWED_RIGHTS={"creator_owned","cc0","cc_by","cc_by_sa","public_domain"}
class ProductionError(RuntimeError): pass
def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    try: return subprocess.run(command,check=True,capture_output=True,text=True)
    except subprocess.CalledProcessError as exc:
        detail=(exc.stderr or exc.stdout or str(exc))[-2500:]
        raise ProductionError(f"Command failed: {' '.join(command[:5])}...\n{detail}") from exc
def _probe(path: Path) -> dict[str,Any]:
    return json.loads(_run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)]).stdout)
def _seconds(stream: dict[str,Any],fallback: float=0.0)->float:
    try:return float(stream.get("duration",fallback))
    except (TypeError,ValueError):return fallback
def _srt_time(seconds: float)->str:
    millis=int(round(seconds*1000)); hours,millis=divmod(millis,3600000); minutes,millis=divmod(millis,60000); secs,millis=divmod(millis,1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"
def validate_manifest(manifest: dict[str,Any])->None:
    if not manifest.get("title") or not manifest.get("scenes"): raise ProductionError("Manifest requires title and at least one scene")
    for index,scene in enumerate(manifest["scenes"],1):
        for field in ("asset_path","on_screen_text"):
            if not scene.get(field): raise ProductionError(f"Scene {index} is missing {field}")
        if not Path(scene["asset_path"]).is_file(): raise ProductionError(f"Scene {index} asset does not exist: {scene['asset_path']}")
        rights=scene.get("rights_basis")
        if rights not in ALLOWED_RIGHTS: raise ProductionError(f"Scene {index} has unapproved or missing rights_basis")
        if rights!="creator_owned" and not scene.get("source_url"): raise ProductionError(f"Scene {index} needs source_url for licensed media")
        if rights in {"cc_by","cc_by_sa"} and not scene.get("creator"): raise ProductionError(f"Scene {index} needs creator attribution")
        if not scene.get("voiceover") and not scene.get("audio_path"): raise ProductionError(f"Scene {index} needs voiceover text or recorded audio_path")
def render_reel(manifest: dict[str,Any],output_path: str|Path,*,tts_voice: str="hi",tts_provider: str|None=None,google_tts_voice: str="hi-IN-Neural2-B")->dict[str,Any]:
    validate_manifest(manifest)
    for binary in ("ffmpeg","ffprobe"):
        if not shutil.which(binary): raise ProductionError(f"Required system dependency not found: {binary}")
    output=Path(output_path).resolve(); output.parent.mkdir(parents=True,exist_ok=True)
    work=output.parent/f".{output.stem}_work"; work.mkdir(parents=True,exist_ok=True)
    video_segments=[]; audio_segments=[]; subtitle_rows=[]; credits=[]; cursor=0.0
    try:
        for index,scene in enumerate(manifest["scenes"],1):
            asset=Path(scene["asset_path"]).resolve()
            audio=Path(scene["audio_path"]).resolve() if scene.get("audio_path") else work/f"voice_{index:02}.wav"
            if not scene.get("audio_path"): synthesize_speech(scene.get("tts_text") or scene["voiceover"],audio,provider=tts_provider,voice=tts_voice,google_voice=google_tts_voice)
            if not audio.is_file(): raise ProductionError(f"Scene {index} audio file missing: {audio}")
            audio_info=_probe(audio); audio_stream=next((s for s in audio_info.get("streams",[]) if s.get("codec_type")=="audio"),None)
            if not audio_stream: raise ProductionError(f"Scene {index} audio_path has no audio stream")
            audio_duration=_seconds(audio_stream,_seconds(audio_info.get("format",{})))
            duration=max(float(scene.get("duration_seconds",0)),audio_duration+0.35)
            if duration<=0: raise ProductionError(f"Scene {index} has invalid duration")
            video_segment=work/f"video_{index:02}.mp4"; suffix=asset.suffix.lower()
            if suffix in {".jpg",".jpeg",".png",".webp",".bmp"}:
                command=["ffmpeg","-y","-loop","1","-i",str(asset),"-t",f"{duration:.3f}","-vf","scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p","-an","-c:v","libx264","-preset","veryfast","-crf","21","-r","30",str(video_segment)]
            else:
                command=["ffmpeg","-y","-stream_loop","-1","-i",str(asset),"-t",f"{duration:.3f}","-vf","scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p","-an","-c:v","libx264","-preset","veryfast","-crf","21","-r","30",str(video_segment)]
            _run(command)
            padded_audio=work/f"audio_{index:02}.m4a"
            _run(["ffmpeg","-y","-i",str(audio),"-af","apad","-t",f"{duration:.3f}","-c:a","aac","-b:a","160k",str(padded_audio)])
            video_segments.append(video_segment); audio_segments.append(padded_audio)
            subtitle=str(scene["on_screen_text"]).replace("\n"," ").strip()
            subtitle_rows.append(f"{index}\n{_srt_time(cursor)} --> {_srt_time(cursor+duration)}\n{subtitle}\n")
            cursor+=duration
            if scene.get("rights_basis")!="creator_owned":
                credits.append({"creator":scene.get("creator","Not stated"),"source_url":scene.get("source_url"),
                  "license":scene.get("license",scene.get("rights_basis")),"license_url":scene.get("license_url","")})
        def write_concat(path:Path,items:list[Path])->None:
            path.write_text("\n".join("file '"+str(item).replace("'","'\\''")+"'" for item in items),encoding="utf-8")
        video_list=work/"video.txt"; audio_list=work/"audio.txt"; write_concat(video_list,video_segments); write_concat(audio_list,audio_segments)
        joined_video=work/"joined_video.mp4"; joined_audio=work/"joined_audio.m4a"
        _run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(video_list),"-c","copy",str(joined_video)])
        _run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(audio_list),"-c","copy",str(joined_audio)])
        srt=work/"captions.srt"; srt.write_text("\n".join(subtitle_rows),encoding="utf-8")
        escaped=str(srt).replace("\\","/").replace(":","\\:").replace("'","\\'")
        _run(["ffmpeg","-y","-i",str(joined_video),"-i",str(joined_audio),"-vf",f"subtitles='{escaped}'","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","160k","-movflags","+faststart","-shortest",str(output)])
        report=validate_render(output); subtitle_output=output.parent/f"{output.stem}.srt"; shutil.copy2(srt,subtitle_output)
        report.update({"title":manifest["title"],"duration_seconds":round(cursor,2),"source_credits":credits,"subtitle_file":str(subtitle_output)})
        (output.parent/f"{output.stem}.credits.json").write_text(json.dumps(credits,indent=2,ensure_ascii=False),encoding="utf-8")
        return report
    finally: shutil.rmtree(work,ignore_errors=True)
def validate_render(path: str|Path)->dict[str,Any]:
    target=Path(path)
    if not target.is_file() or target.stat().st_size<10000: raise ProductionError("Rendered output is missing or implausibly small")
    info=_probe(target); streams=info.get("streams",[])
    video=next((s for s in streams if s.get("codec_type")=="video"),None); audio=next((s for s in streams if s.get("codec_type")=="audio"),None)
    if not video or not audio: raise ProductionError("Output must contain both video and audio streams")
    if video.get("codec_name")!="h264" or video.get("width")!=1080 or video.get("height")!=1920: raise ProductionError("Output is not 1080x1920 H.264 video")
    if audio.get("codec_name")!="aac": raise ProductionError("Output audio is not AAC")
    return {"path":str(target),"size_bytes":target.stat().st_size,"video_codec":video.get("codec_name"),"audio_codec":audio.get("codec_name"),"width":video.get("width"),"height":video.get("height"),"frame_rate":video.get("r_frame_rate"),"duration":info.get("format",{}).get("duration"),"playable_probe_passed":True}
