import json
import time
import urllib.parse
import urllib.request

from device_config import DEVICE_ENTRIES

API = "https://commons.wikimedia.org/w/api.php"
UA = "MedalBot/1.0"


def check(name):
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": f"File:{name}",
            "prop": "imageinfo",
            "iiprop": "url",
            "format": "json",
        }
    )
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    try:
        data = json.loads(urllib.request.urlopen(req, timeout=30).read())
        for p in data["query"]["pages"].values():
            if "missing" in p:
                return False
            if p.get("imageinfo"):
                return True
        return False
    except Exception as e:
        return str(e)


files = set()
for e in DEVICE_ENTRIES:
    files.update((e.get("files") or {}).values())

ok, bad = [], []
for i, f in enumerate(sorted(files)):
    time.sleep(0.6)
    r = check(f)
    if r is True:
        ok.append(f)
    else:
        bad.append((f, r))
    print(("OK" if r is True else "BAD"), f)

print("\nOK", len(ok), "BAD", len(bad))
open(r"e:\1freelancer\medal3\data\bad_files.json", "w", encoding="utf-8").write(
    json.dumps(bad, indent=2)
)
