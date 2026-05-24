import json
import time
import urllib.parse
import urllib.request

from uk_device_config import DEVICE_ENTRIES

API = "https://commons.wikimedia.org/w/api.php"
UA = "MedalBot/1.0"


def resolve(fn: str) -> str:
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": f"File:{fn}",
            "prop": "imageinfo",
            "iiprop": "url|thumburl|mime",
            "iiurlwidth": 800,
            "format": "json",
        }
    )
    d = json.loads(
        urllib.request.urlopen(
            urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA}), timeout=60
        ).read()
    )
    for p in d.get("query", {}).get("pages", {}).values():
        if "missing" in p:
            return "MISSING"
        info = (p.get("imageinfo") or [None])[0]
        if not info:
            return "NO_INFO"
        mime = (info.get("mime") or "").lower()
        if mime == "image/svg+xml" or fn.lower().endswith(".svg"):
            return info.get("thumburl") or info.get("url") or "NO_URL"
        return info.get("url") or "NO_URL"
    return "MISSING"


for e in DEVICE_ENTRIES:
    fn = e["commons_file"]
    time.sleep(0.6)
    r = resolve(fn)
    status = "OK" if r not in ("MISSING", "NO_INFO", "NO_URL") else r
    print(f"{status:8} {fn}")
