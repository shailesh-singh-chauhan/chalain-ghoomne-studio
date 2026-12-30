"""Free-media discovery and download helpers for Wikimedia Commons."""
from __future__ import annotations
import html, json, re, urllib.parse, urllib.request
from pathlib import Path
from typing import Any
API_URL = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "ChalainGhoomneStudio/0.1 (travel media sourcing)"
ALLOWED_LICENSES = ("cc0", "cc by", "cc-by", "public domain", "cc by-sa", "cc-by-sa")
def _clean(value: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", value or "")).strip()
def search_commons(query: str, *, limit: int = 12, media_type: str = "image") -> list[dict[str, Any]]:
    if not query.strip(): raise ValueError("A search query is required")
    if media_type not in {"image", "video"}: raise ValueError("media_type must be image or video")
    params=urllib.parse.urlencode({"action":"query","generator":"search","gsrsearch":f"{query} filetype:{'bitmap' if media_type=='image' else 'video'}","gsrnamespace":6,"gsrlimit":max(1,min(limit,30)),"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1920,"format":"json","formatversion":2})
    request=urllib.request.Request(f"{API_URL}?{params}",headers={"User-Agent":USER_AGENT})
    with urllib.request.urlopen(request,timeout=25) as response: payload=json.loads(response.read().decode("utf-8"))
    results=[]
    for page in payload.get("query",{}).get("pages",[]):
        info=(page.get("imageinfo") or [{}])[0]; meta=info.get("extmetadata") or {}
        license_name=_clean((meta.get("LicenseShortName") or {}).get("value",""))
        if not any(token in license_name.lower() for token in ALLOWED_LICENSES): continue
        results.append({"title":page.get("title",""),"description":_clean((meta.get("ImageDescription") or {}).get("value","")),
          "creator":_clean((meta.get("Artist") or {}).get("value","")),"license":license_name,
          "license_url":_clean((meta.get("LicenseUrl") or {}).get("value","")),
          "source_page_url":info.get("descriptionurl",""),"download_url":info.get("url",""),
          "media_type":media_type,"rights_basis":"wikimedia_commons_license_review_required"})
    return results
def download_asset(asset: dict[str, Any], destination: str | Path, *, max_bytes: int = 80_000_000) -> Path:
    url=asset.get("download_url","")
    if not url.startswith("https://"): raise ValueError("Asset must have an HTTPS download_url")
    target=Path(destination); target.parent.mkdir(parents=True,exist_ok=True)
    request=urllib.request.Request(url,headers={"User-Agent":USER_AGENT})
    with urllib.request.urlopen(request,timeout=45) as response:
        content_type=response.headers.get("Content-Type",""); data=response.read(max_bytes+1)
    if len(data)>max_bytes: raise ValueError("Asset exceeds the configured download size limit")
    if not content_type.startswith(("image/","video/")): raise ValueError(f"Unexpected media content type: {content_type}")
    target.write_bytes(data); return target
