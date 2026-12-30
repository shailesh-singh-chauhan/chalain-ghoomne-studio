#!/usr/bin/env python3
"""Fetch allow-listed Wikimedia Commons originals for a pilot and emit an auditable manifest."""
from __future__ import annotations
import argparse, hashlib, json, re, sys, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ALLOWED_HOST = "upload.wikimedia.org"
MAX_BYTES = 20 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg": (".jpg", b"\xff\xd8\xff"), "image/png": (".png", b"\x89PNG\r\n\x1a\n"), "image/webp": (".webp", b"RIFF")}
UA = "ChalainGhoomneStudio/1.0 (licensed media workflow)"

def fail(message):
    raise RuntimeError(message)

def download(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST or parsed.username or parsed.password:
        fail(f"Blocked non-allow-listed URL: {url}")
    last_error = None
    for attempt in range(3):
        try:
            req = Request(url, headers={"User-Agent": UA, "Accept": "image/jpeg,image/png,image/webp"})
            with urlopen(req, timeout=35) as response:
                final = urlparse(response.geturl())
                if final.scheme != "https" or final.hostname != ALLOWED_HOST:
                    fail(f"Redirect left allow-listed host: {response.geturl()}")
                mime = response.headers.get_content_type().lower()
                if mime not in ALLOWED_TYPES:
                    fail(f"Unsupported content type {mime} for {url}")
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    fail(f"File exceeds {MAX_BYTES} bytes: {url}")
                ext, magic = ALLOWED_TYPES[mime]
                if not data.startswith(magic):
                    fail(f"File signature does not match {mime}: {url}")
                if mime == "image/webp" and (len(data) < 12 or data[8:12] != b"WEBP"):
                    fail(f"Invalid WebP signature: {url}")
                return data, mime
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2 ** attempt)
    fail(f"Download failed after 3 attempts: {last_error}")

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
                "policy": "Original Wikimedia upload URLs only; originals remain unmodified.",
                "assets": [], "errors": []}
    seen = set()
    for item in assets:
        aid = str(item.get("asset_id", "unknown"))
        try:
            if aid in seen:
                fail(f"Duplicate asset_id: {aid}")
            seen.add(aid)
            data, mime = download(str(item.get("original_url", "")))
            ext = ALLOWED_TYPES[mime][0]
            filename = re.sub(r"[^A-Za-z0-9_-]", "_", aid) + ext
            (out / filename).write_bytes(data)
            manifest["assets"].append({
                "asset_id": aid, "filename": filename, "bytes": len(data),
                "mime_type": mime, "sha256": hashlib.sha256(data).hexdigest(),
                "subject": item.get("subject"), "creator": item.get("creator"),
                "file_page": item.get("file_page"), "original_url": item.get("original_url"),
                "license": item.get("license"), "license_url": item.get("license_url"),
                "scenes": item.get("scenes", []),
                "status": "downloaded_signature_checked_visual_review_pending",
                "ethical_note": item.get("ethical_note")})
            print(f"OK {aid}: {len(data)} bytes ({mime})")
        except Exception as exc:
            manifest["errors"].append({"asset_id": aid, "error": str(exc)})
            print(f"ERROR {aid}: {exc}", file=sys.stderr)
    (out / "download-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Downloaded {len(manifest['assets'])}/{len(assets)} assets; errors={len(manifest['errors'])}")
    return 0 if manifest["assets"] else 2

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"FATAL: {exc}", file=sys.stderr)
        raise SystemExit(2)
