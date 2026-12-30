#!/usr/bin/env python3
"""Fetch Wikimedia Commons thumbnail renditions via the Commons API."""
from __future__ import annotations
import argparse, hashlib, json, re, sys, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, unquote, urlencode
from urllib.request import Request, urlopen

ALLOWED_HOST = "upload.wikimedia.org"
API_HOST = "commons.wikimedia.org"
MAX_BYTES = 20 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg": (".jpg", b"\xff\xd8\xff"), "image/png": (".png", b"\x89PNG\r\n\x1a\n"), "image/webp": (".webp", b"RIFF")}
UA = "CHALAIN-GHOOMNE media workflow/1.0 (https://github.com/shailesh-singh-chauhan/chalain-ghoomne-studio)"

def fail(message):
    raise RuntimeError(message)

def request_bytes(url, accept="*/*"):
    req = Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urlopen(req, timeout=40) as response:
        final = urlparse(response.geturl())
        if final.scheme != "https" or not (final.hostname == ALLOWED_HOST or final.hostname == API_HOST or (final.hostname and final.hostname.endswith(".wikimedia.org"))):
            fail("Request redirected to an unapproved host: " + response.geturl())
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            fail("Response exceeded size limit")
        return data, response.headers

def resolve_thumbnail(original):
    parsed = urlparse(original)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
        fail("Blocked non-allow-listed original URL: " + original)
    filename = unquote(parsed.path.rsplit("/", 1)[-1])
    if not filename:
        fail("Missing filename in original URL")
    params = urlencode({"action":"query","titles":"File:"+filename,"prop":"imageinfo","iiprop":"url","iiurlwidth":"800","format":"json","formatversion":"2"})
    api_url = "https://" + API_HOST + "/w/api.php?" + params
    last_error = None
    for attempt in range(3):
        try:
            data, headers = request_bytes(api_url, "application/json")
            payload = json.loads(data.decode("utf-8"))
            pages = payload.get("query", {}).get("pages", [])
            if not pages or "imageinfo" not in pages[0]:
                fail("Commons API returned no imageinfo for File:" + filename)
            info = pages[0]["imageinfo"][0]
            thumb = info.get("thumburl") or info.get("url")
            if not thumb:
                fail("Commons API returned no downloadable URL for File:" + filename)
            p = urlparse(thumb)
            if p.scheme != "https" or not (p.hostname == ALLOWED_HOST or (p.hostname and p.hostname.endswith(".wikimedia.org"))):
                fail("Commons API returned an unapproved image host: " + str(p.hostname))
            return thumb
        except HTTPError as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(30 * (attempt + 1))
        except (URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(10 * (attempt + 1))
    fail("Commons API lookup failed: " + str(last_error))

def download(url):
    last_error = None
    for attempt in range(3):
        try:
            data, headers = request_bytes(url, "image/jpeg,image/png,image/webp")
            mime = headers.get_content_type().lower()
            if mime not in ALLOWED_TYPES:
                fail("Unsupported content type " + mime)
            ext, magic = ALLOWED_TYPES[mime]
            if not data.startswith(magic):
                fail("File signature does not match " + mime)
            if mime == "image/webp" and (len(data) < 12 or data[8:12] != b"WEBP"):
                fail("Invalid WebP signature")
            return data, mime
        except HTTPError as exc:
            last_error = exc
            if attempt < 2:
                wait = 60 * (attempt + 1) if exc.code == 429 else 10 * (attempt + 1)
                print("Wikimedia HTTP " + str(exc.code) + "; waiting " + str(wait) + "s", file=sys.stderr)
                time.sleep(wait)
        except (URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(10 * (attempt + 1))
    fail("Image download failed: " + str(last_error))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    source, out = Path(args.candidates), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    records = json.loads(source.read_text(encoding="utf-8"))
    assets = records.get("assets")
    if not isinstance(assets, list) or not assets:
        fail("Candidate file must contain a non-empty assets array")
    manifest = {"pilot": records.get("pilot", source.parent.name),
                "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "policy": "Commons API-selected 800px thumbnail renditions; provenance and original licensing retained.",
                "assets": [], "errors": []}
    seen = set()
    for item in assets:
        aid = str(item.get("asset_id", "unknown"))
        try:
            if aid in seen:
                fail("Duplicate asset_id: " + aid)
            seen.add(aid)
            original = str(item.get("original_url", ""))
            rendition = resolve_thumbnail(original)
            time.sleep(4)
            data, mime = download(rendition)
            ext = ALLOWED_TYPES[mime][0]
            filename = re.sub(r"[^A-Za-z0-9_-]", "_", aid) + ext
            (out / filename).write_bytes(data)
            manifest["assets"].append({
                "asset_id": aid, "filename": filename, "bytes": len(data),
                "mime_type": mime, "sha256": hashlib.sha256(data).hexdigest(),
                "subject": item.get("subject"), "creator": item.get("creator"),
                "file_page": item.get("file_page"), "original_url": original,
                "downloaded_url": rendition, "license": item.get("license"),
                "license_url": item.get("license_url"), "scenes": item.get("scenes", []),
                "status": "downloaded_signature_checked_visual_review_pending",
                "ethical_note": item.get("ethical_note")})
            print("OK " + aid + ": " + str(len(data)) + " bytes (" + mime + ")")
            time.sleep(12)
        except Exception as exc:
            manifest["errors"].append({"asset_id": aid, "error": str(exc)})
            print("ERROR " + aid + ": " + str(exc), file=sys.stderr)
    (out / "download-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Downloaded " + str(len(manifest["assets"])) + "/" + str(len(assets)) + " assets; errors=" + str(len(manifest["errors"])))
    return 0 if manifest["assets"] else 2

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("FATAL: " + str(exc), file=sys.stderr)
        raise SystemExit(2)
