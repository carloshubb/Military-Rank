"""Add exact Award numeral URLs to commons_urls.json (from Commons API)."""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
OUT = Path(__file__).resolve().parent.parent / "data" / "commons_urls.json"

NUMERALS = [f"Award numeral {i}.svg" for i in range(1, 10)]
NUMERALS += [f"Award numeral {i}.png" for i in (1, 5, 6, 8, 9)]
NUMERALS.append("Award numeral 5 golden.png")


def main():
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    titles = "|".join(f"File:{n}" for n in NUMERALS)
    q = urllib.parse.urlencode(
        {"action": "query", "titles": titles, "prop": "imageinfo", "iiprop": "url", "format": "json"}
    )
    time.sleep(2)
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "MedalBot/1.0"})
    resp = json.loads(urllib.request.urlopen(req, timeout=60).read())
    for p in resp.get("query", {}).get("pages", {}).values():
        if "imageinfo" in p:
            name = p["title"].replace("File:", "")
            data[name] = p["imageinfo"][0]["url"]
            print("OK", name)
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("total", len(data))


if __name__ == "__main__":
    main()
