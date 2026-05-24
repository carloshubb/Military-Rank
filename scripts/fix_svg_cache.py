"""Normalize commons_urls.json: SVG entries should use raster thumb URLs."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_PATH = ROOT / "data" / "commons_urls.json"
API = "https://commons.wikimedia.org/w/api.php"
UA = "MedalBot/1.0 (medal3 fix svg cache)"


def thumb_for(title: str) -> str | None:
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title if title.startswith("File:") else f"File:{title}",
            "prop": "imageinfo",
            "iiprop": "url|thumburl|mime",
            "iiurlwidth": 960,
            "format": "json",
        }
    )
    time.sleep(1.0)
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    data = json.loads(urllib.request.urlopen(req, timeout=90).read())
    for p in data.get("query", {}).get("pages", {}).values():
        info = (p.get("imageinfo") or [None])[0]
        if not info:
            continue
        mime = (info.get("mime") or "").lower()
        if mime == "image/svg+xml" or title.lower().endswith(".svg"):
            return info.get("thumburl") or info.get("url")
        return info.get("url")
    return None


def main():
    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    seen: set[str] = set()
    for key in list(cache.keys()):
        if key in seen:
            continue
        seen.add(key)
        url = cache[key]
        if not url:
            continue
        if key.lower().endswith(".svg") and url.lower().endswith(".svg"):
            thumb = thumb_for(key)
            if thumb and thumb != url:
                cache[key] = thumb
                alt = key.replace("_", " ")
                if alt != key:
                    cache[alt] = thumb
                print("fixed", key)
    CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
