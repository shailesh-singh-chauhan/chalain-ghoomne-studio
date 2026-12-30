"""Grounded Hinglish short-form editorial pack generator."""
from __future__ import annotations
from typing import Any

class EditorialInputError(ValueError):
    pass

def create_reel_draft(research: dict[str, Any], *, target_seconds: int = 40) -> dict[str, Any]:
    if not research.get("editorial_ready"):
        raise EditorialInputError("Research pack is not cleared for editorial")
    usable = [claim for claim in research.get("claims", []) if claim.get("use_in_script")]
    if not usable:
        raise EditorialInputError("No source-backed claims are available for the script")
    destination, angle = research["destination"], research["angle"]
    practicalities = research.get("travel_practicalities", {})
    hook = f"{destination} jaana hai? Plan banane se pehle ye 3 baatein jaan lo."
    scenes = [{"scene":1,"seconds":4,"purpose":"hook","voiceover":hook,
               "on_screen_text":f"{destination} — plan smart, travel better",
               "visual_direction":"Strong establishing shot; use a verified, licensed asset.","claim_ids":[]}]
    for index, claim in enumerate(usable[:5], start=2):
        scenes.append({"scene":index,"seconds":6,"purpose":"useful_fact","voiceover":claim["text"],
                       "on_screen_text":claim["text"],
                       "visual_direction":"Show footage that directly illustrates this claim; do not substitute unrelated stock.",
                       "claim_ids":[claim["claim_id"]],"source_ids":claim["source_ids"]})
    practical_lines = [f"{key.replace('_',' ').title()}: {value}" for key,value in practicalities.items()
                       if value not in (None, "", [], {})]
    if practical_lines:
        scenes.append({"scene":len(scenes)+1,"seconds":5,"purpose":"practical_summary",
                       "voiceover":"Quick planning note: " + "; ".join(practical_lines),
                       "on_screen_text":"Save this for planning","visual_direction":"Relevant map or practical travel visual.",
                       "claim_ids":[],"source_ids":[]})
    scenes.append({"scene":len(scenes)+1,"seconds":4,"purpose":"cta",
                   "voiceover":"Aisi practical travel guides ke liye CHALAIN GHOOMNE ko follow karo. Aur isse save kar lo apne next trip ke liye.",
                   "on_screen_text":"Save • Share • Follow @chalain.ghoomne",
                   "visual_direction":"Brand end frame over a destination shot.","claim_ids":[]})
    sources_by_id = {source["source_id"]:source for source in research["sources"]}
    cited_ids = sorted({sid for scene in scenes for sid in scene.get("source_ids", [])})
    return {"schema_version":"1.0","content_topic":research["topic"],"destination":destination,
            "editorial_angle":angle,"language":"natural Hindi + familiar English travel terms",
            "format":"reel_9x16","target_seconds":target_seconds,
            "estimated_seconds":sum(scene["seconds"] for scene in scenes),"hook":hook,"scenes":scenes,
            "voiceover_full":"\n".join(scene["voiceover"] for scene in scenes),
            "caption":f"{destination} ko smartly explore karne ka plan? Ye guide save kar lo.\n\n{angle}\n\n#ChalainGhoomne #TravelIndia #TravelGuide",
            "cta":"Save this guide and follow @chalain.ghoomne",
            "source_manifest":[sources_by_id[source_id] for source_id in cited_ids],
            "editorial_notes":["No first-person travel experience has been fabricated.",
             "Every factual scene maps to source IDs in the research pack.",
             "Verify current prices, opening hours and access rules before publishing.",
             "Replace generic visual directions with actual licensed asset IDs during production."]}
