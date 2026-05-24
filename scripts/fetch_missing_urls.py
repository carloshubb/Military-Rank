"""Batch-fetch Commons URLs for files in quality_manifest missing from cache."""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
MANIFEST = Path(__file__).resolve().parent.parent / "data" / "quality_manifest.json"
CACHE = Path(__file__).resolve().parent.parent / "data" / "commons_urls.json"


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    need = sorted({m["file"] for m in manifest if m.get("file") and m["file"] not in cache})
    print("Need URLs for", len(need), "files")

    for i in range(0, len(need), 8):
        batch = need[i : i + 8]
        titles = "|".join(f"File:{n}" for n in batch)
        q = urllib.parse.urlencode(
            {
                "action": "query",
                "titles": titles,
                "prop": "imageinfo",
                "iiprop": "url|thumburl|mime",
                "iiurlwidth": 400,
            }
        )
        time.sleep(4)
        req = urllib.request.Request(
            f"{API}?{q}&format=json", headers={"User-Agent": "MedalBot/1.0"}
        )
        try:
            data = json.loads(urllib.request.urlopen(req, timeout=90).read())
            for p in data.get("query", {}).get("pages", {}).values():
                if "missing" in p:
                    continue
                name = p.get("title", "").replace("File:", "")
                info = (p.get("imageinfo") or [None])[0]
                if not info:
                    continue
                mime = (info.get("mime") or "").lower()
                if mime == "image/svg+xml" or name.lower().endswith(".svg"):
                    url = info.get("thumburl") or info.get("url")
                else:
                    url = info.get("url")
                if url:
                    cache[name] = url
                    print("OK", name)
        except Exception as e:
            print("batch fail", e)

    CACHE.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
    print("cache size", len(cache))


if __name__ == "__main__":
    main()
