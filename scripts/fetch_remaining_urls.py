"""One-time: fetch Commons imageinfo URLs for files missing from commons_urls.json."""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
UA = "MedalBot/1.0"
DATA = Path(r"e:\1freelancer\medal3\data\commons_urls.json")

MISSING = [
    '"A"_Device_Atlantic.png',
    "'W'_Wake_Island_Device.png",
    "Award numeral 1.svg",
    "Award numeral 5.svg",
    "Award numeral 6.svg",
    "Award numeral 8.svg",
    "Award numeral 9.svg",
    "Battle Effectiveness Award device.svg",
    "Enlistment Bar.jpg",
    "Good Conduct Loop.jpg",
    "MarksmanDevice.jpg",
    "Wintered_Over_Device_Bronze.png",
    "Wintered_Over_Device_Gold.png",
]

existing = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
# merge, do not replace entire file

for i in range(0, len(MISSING), 5):
    batch = MISSING[i : i + 5]
    titles = "|".join(f"File:{n}" for n in batch)
    q = urllib.parse.urlencode(
        {"action": "query", "titles": titles, "prop": "imageinfo", "iiprop": "url", "format": "json"}
    )
    time.sleep(3)
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    for p in data.get("query", {}).get("pages", {}).values():
        if "imageinfo" in p:
            name = p["title"].replace("File:", "")
            existing[name] = p["imageinfo"][0]["url"]
            print("OK", name)

DATA.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
print("total urls", len(existing))
