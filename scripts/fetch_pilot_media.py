#!/usr/bin/env python3
"""Fetch Wikimedia Commons thumbnail renditions and emit an auditable manifest."""
from __future__ import annotations
import argparse, hashlib, json, re, sys, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ALLOWED_HOST = "upload.wikimedia.org"
MAX_BYTES = 20 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg": (".jpg", b"\xff\xd8\xff"), "image/png": (".png", b"\x89PNG\r\n\x1a\n"), "image/webp": (".webp", b"RIFF")}
UA = "CHALAIN-GHOOMNE media workflow/1.0 (licensed Commons thumbnails; https://github.com/shailesh-singh-chauhan/chalain-ghoomne-studio)"

def fail(message):
    raise RuntimeError(message)

def thumbnail_url(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
        fail("Blocked non-allow-listed URL: " + url)
    marker = "/wikipedia/commons/"
    if marker not in parsed.path:
        fail("Not a Wikimedia Commons original path: " + url)
    prefix, tail = parsed.path.split(marker, 1)
    filename = tail.rsplit("/", 1)[-1]
    if not filename:
        fail("Missing filename in Commons URL: " + url)
    return "https://" + ALLOWED_HOST + prefix + marker + "thumb/" + tail + "/1024px-" + filename

def download(url):
    url = thumbnail_url(url)
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST or parsed.username or parsed.password:
        fail("Blocked non-allow-listed URL: " + url)
    last_error = None
    for attempt in range(3):
        try:
            req = Request(url, headers={"User-Agent": UA, "Accept": "image/jpeg,image/png,image/webp"})
            with urlopen(req, timeout=35) as response:
                final = urlparse(response.geturl())
                if final.scheme != "https" or final.hostname != ALLOWED_HOST:
                    fail("Redirect left allow-listed host: " + response.geturl())
                mime = response.headers.get_content_type().lower()
                if mime not in ALLOWED_TYPES:
                    fail("Unsupported content type " + mime + " for " + url)
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    fail("File exceeds size limit: " + url)
                ext, magic = ALLOWED_TYPES[mime]
                if not data.startswith(magic):
                    fail("File signature does not match " + mime + ": " + url)
                if mime == "image/webp" and (len(data) < 12 or data[8:12] != b"WEBP"):
                    fail("Invalid WebP signature: " + url)
                return data, mime
        except HTTPError as exc:
            last_error = exc
            if exc.code == 429 and attempt < 2:
                retry_after = exc.headers.get("Retry-After")
                try:
                    wait = min(120, max(30, int(retry_after))) if retry_after else 60 * (attempt + 1)
                except ValueError:
                    wait = 60 * (attempt + 1)
                print("Wikimedia rate limit; respecting backoff for " + str(wait) + "s", file=sys.stderr)
                time.sleep(wait)
            elif attempt < 2:
                time.sleep(5 * (attempt + 1))
        except (URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    fail("Download failed after 3 attempts: " + str(last_error))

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
                "policy": "Wikimedia 1024px thumbnail renditions; source originals remain unchanged and provenance retained.",
                "assets": [], "errors": []}
    seen = set()
    for item in assets:
        aid = str(item.get("asset_id", "unknown"))
        try:
            if aid in seen:
                fail("Duplicate asset_id: " + aid)
            seen.add(aid)
            original = str(item.get("original_url", ""))
            rendition = thumbnail_url(original)
            data, mime = download(original)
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
