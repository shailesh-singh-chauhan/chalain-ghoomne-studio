"""Command-line entry point for the CHALAIN GHOOMNE studio manager."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from agents.approval import approve_content, build_approval_packet, export_manual_schedule_package, mark_manually_scheduled, request_revision
from agents.editorial import create_reel_draft
from agents.media_library import download_asset, search_commons
from agents.production import render_reel, validate_manifest
from agents.quality import quality_gate
from agents.research import build_research_pack
from engine.manager import StudioManager
from engine.pipeline import run_pipeline
from engine.store import StudioStore

def build_parser()->argparse.ArgumentParser:
    parser=argparse.ArgumentParser(description="CHALAIN GHOOMNE AI Travel Content Studio")
    parser.add_argument("--db",default="data/studio.db",help="SQLite database path")
    commands=parser.add_subparsers(dest="command")
    commands.add_parser("status",help="Show studio queue summary")
    add=commands.add_parser("add",help="Add a content idea"); add.add_argument("title")
    listing=commands.add_parser("list",help="List content items"); listing.add_argument("--status")
    show=commands.add_parser("show",help="Show a content item and its tasks"); show.add_argument("content_id")
    task=commands.add_parser("task",help="Assign a task to an agent"); task.add_argument("content_id"); task.add_argument("agent"); task.add_argument("task_type"); task.add_argument("--key")
    done=commands.add_parser("complete",help="Mark a task successful"); done.add_argument("task_id"); done.add_argument("--output")
    failed=commands.add_parser("fail",help="Record a task failure and apply retry policy"); failed.add_argument("task_id"); failed.add_argument("error")
    retry=commands.add_parser("retry",help="Requeue a retryable task"); retry.add_argument("task_id")
    research=commands.add_parser("research",help="Validate a source-backed research JSON file"); research.add_argument("input"); research.add_argument("--output")
    script=commands.add_parser("script",help="Create a grounded Hinglish Reel draft from a research pack"); script.add_argument("input"); script.add_argument("--output"); script.add_argument("--seconds",type=int,default=40)
    media=commands.add_parser("media-search",help="Find openly licensed candidates on Wikimedia Commons"); media.add_argument("query"); media.add_argument("--type",choices=["image","video"],default="image"); media.add_argument("--limit",type=int,default=12)
    download=commands.add_parser("media-download",help="Download a selected Commons asset JSON record"); download.add_argument("input"); download.add_argument("output")
    render=commands.add_parser("render",help="Render and validate a vertical Reel from a production manifest"); render.add_argument("manifest"); render.add_argument("output"); render.add_argument("--tts-voice",default="hi"); render.add_argument("--report")
    qa=commands.add_parser("qa",help="Run independent editorial and render quality gates"); qa.add_argument("research"); qa.add_argument("draft"); qa.add_argument("render_report")
    packet=commands.add_parser("approval-packet",help="Build founder review packet for QA-passed content"); packet.add_argument("content_id"); packet.add_argument("research"); packet.add_argument("draft"); packet.add_argument("render_report"); packet.add_argument("qa_report"); packet.add_argument("output")
    approve=commands.add_parser("approve",help="Approve the exact current content version"); approve.add_argument("content_id"); approve.add_argument("--version",type=int,required=True)
    revision=commands.add_parser("request-revision",help="Send content back for revision"); revision.add_argument("content_id")
    export=commands.add_parser("schedule-export",help="Export a manually approved platform upload package"); export.add_argument("content_id"); export.add_argument("draft"); export.add_argument("render_report"); export.add_argument("output")
    scheduled=commands.add_parser("mark-scheduled",help="Record that approved content was manually scheduled"); scheduled.add_argument("content_id")
    move=commands.add_parser("transition",help="Move content through guarded workflow"); move.add_argument("content_id"); move.add_argument("target"); move.add_argument("--approved-version",type=int)
    pipeline=commands.add_parser("pipeline",help="Run the guarded end-to-end content pipeline"); pipeline.add_argument("research_input"); pipeline.add_argument("--manifest"); pipeline.add_argument("--output-dir",default="output"); pipeline.add_argument("--seconds",type=int,default=40); pipeline.add_argument("--tts-voice",default="hi")
    return parser

def main()->None:
    args=build_parser().parse_args()
    if args.command=="research":
        result=build_research_pack(json.loads(Path(args.input).read_text(encoding="utf-8")))
        if args.output:
            Path(args.output).parent.mkdir(parents=True,exist_ok=True); Path(args.output).write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    elif args.command=="script":
        result=create_reel_draft(json.loads(Path(args.input).read_text(encoding="utf-8")),target_seconds=args.seconds)
        if args.output:
            Path(args.output).parent.mkdir(parents=True,exist_ok=True); Path(args.output).write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    elif args.command=="media-search": result=search_commons(args.query,limit=args.limit,media_type=args.type)
    elif args.command=="media-download": result={"downloaded_path":str(download_asset(json.loads(Path(args.input).read_text(encoding="utf-8")),args.output))}
    elif args.command=="render":
        result=render_reel(json.loads(Path(args.manifest).read_text(encoding="utf-8")),args.output,tts_voice=args.tts_voice)
        if args.report:
            Path(args.report).parent.mkdir(parents=True,exist_ok=True); Path(args.report).write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    elif args.command=="qa":
        result=quality_gate(json.loads(Path(args.research).read_text(encoding="utf-8")),json.loads(Path(args.draft).read_text(encoding="utf-8")),json.loads(Path(args.render_report).read_text(encoding="utf-8")))
        if not result["passed"]:
            print(json.dumps(result,indent=2,ensure_ascii=False)); raise SystemExit(2)
    else:
        store=StudioStore(args.db); manager=StudioManager(store)
        if args.command=="approval-packet":
            result=build_approval_packet(store.get_content(args.content_id),json.loads(Path(args.research).read_text(encoding="utf-8")),json.loads(Path(args.draft).read_text(encoding="utf-8")),json.loads(Path(args.render_report).read_text(encoding="utf-8")),json.loads(Path(args.qa_report).read_text(encoding="utf-8")))
            Path(args.output).parent.mkdir(parents=True,exist_ok=True); Path(args.output).write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
        elif args.command=="approve": result=approve_content(store,args.content_id,args.version)
        elif args.command=="request-revision": result=request_revision(store,args.content_id)
        elif args.command=="schedule-export": result=export_manual_schedule_package(store.get_content(args.content_id),json.loads(Path(args.draft).read_text(encoding="utf-8")),json.loads(Path(args.render_report).read_text(encoding="utf-8")),args.output)
        elif args.command=="mark-scheduled": result=mark_manually_scheduled(store,args.content_id)
        elif args.command in (None,"status"): result=manager.status()
        elif args.command=="add": result=store.add_content(args.title)
        elif args.command=="list": result=store.list_content(args.status)
        elif args.command=="show": result={"content":store.get_content(args.content_id),"tasks":store.list_tasks(args.content_id),"events":store.events(args.content_id)}
        elif args.command=="task": result=manager.assign(args.content_id,args.agent,args.task_type,idempotency_key=args.key)
        elif args.command=="complete": result=manager.complete(args.task_id,args.output)
        elif args.command=="fail": result=manager.fail(args.task_id,args.error)
        elif args.command=="retry": result=manager.retry(args.task_id)
        elif args.command=="pipeline": result=run_pipeline(store,json.loads(Path(args.research_input).read_text(encoding="utf-8")),production_manifest_path=args.manifest,output_dir=args.output_dir,target_seconds=args.seconds,tts_voice=args.tts_voice)
        elif args.command=="transition": result=store.transition_content(args.content_id,args.target,approved_version=args.approved_version)
        else: raise SystemExit("Unknown command")
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=="__main__": main()
