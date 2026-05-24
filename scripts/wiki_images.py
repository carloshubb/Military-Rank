import json
import sys
import urllib.parse
import urllib.request

UA = "MedalBot/1.0"
API = "https://en.wikipedia.org/w/api.php"


def images(page: str) -> list[str]:
    q = urllib.parse.urlencode({"action": "parse", "page": page, "prop": "images", "format": "json"})
    d = json.loads(
        urllib.request.urlopen(
            urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA}), timeout=60
        ).read()
    )
    return [x.replace("File:", "") for x in d.get("parse", {}).get("images", [])]


if __name__ == "__main__":
    for page in sys.argv[1:]:
        print("===", page, "===")
        for i in images(page):
            low = i.lower()
            if any(k in low for k in ("clasp", "bar", "numeral", "commendation", "oak", "rosette", "mid")):
                print(" ", i)
