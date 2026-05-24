"""Find Commons files for UK ribbon devices."""
import json
import time
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = "MedalBot/1.0"

QUERIES = [
    "MID oak leaf United Kingdom",
    "Mention in Despatches oak leaf",
    "UK rosette ribbon bar",
    "King Commendation Brave Conduct",
    "crossed silver oak leaves OBE",
    "campaign clasp UK GSM",
    "Arabic numeral UN medal UK",
    "King Commendation Bravery emblem",
]


def search(q: str):
    params = {
        "action": "query",
        "list": "search",
        "srsearch": q,
        "srnamespace": 6,
        "srlimit": 8,
        "format": "json",
    }
    req = urllib.request.Request(f"{API}?{urllib.parse.urlencode(params)}", headers={"User-Agent": UA})
    return [h["title"] for h in json.loads(urllib.request.urlopen(req, timeout=60).read())["query"]["search"]]


for q in QUERIES:
    time.sleep(1.5)
    print("---", q, "---")
    for t in search(q):
        if "pdf" not in t.lower():
            print(" ", t)
