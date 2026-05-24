import json
import urllib.parse
import urllib.request

COMMONS = "https://commons.wikimedia.org/wiki/Special:FilePath/"
API = "https://commons.wikimedia.org/w/api.php"
UA = "MedalBot/1.0"


def try_dl(name):
    url = COMMONS + urllib.parse.quote(name.replace(" ", "_"))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            return len(r.read())
    except Exception as e:
        return str(e)[:40]


def resolve(title_fragment):
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "list": "search",
            "srsearch": f"filetype:bitmap {title_fragment}",
            "srnamespace": 6,
            "srlimit": 3,
            "format": "json",
        }
    )
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    data = json.loads(urllib.request.urlopen(req, timeout=30).read())
    return [h["title"].replace("File:", "") for h in data["query"]["search"]]


files = [
    "Bronze_oak_leaf-3d.svg",
    "Award-star-gold-3d.svg",
    "Award-star-silver-3d.svg",
    "Arrowhead device.svg",
    "Arrowhead_Device.svg",
    "Bronze-service-star-3d.png",
    "Bronze_service_star-3d.png",
    "Award numeral 3.svg",
    "Award_numeral_3.svg",
    "'C' Device.png",
    "C Device.png",
    "Hourglass device bronze.gif",
    "Hourglass_Device_bronze.gif",
    "Battle_Effectiveness_Award_device.svg",
    "Bronze_M_Device.svg",
    "Fleet_Marine_Force_Combat_Operation_Insignia.svg",
    "MarksmanDevice.jpg",
    "Award_Numerals.png",
    "Silver_and_Bronze_Service_Stars.PNG",
]

for f in files:
    print(try_dl(f), f)

print("\n--- search ---")
for term in ["Arrowhead device", "oak leaf cluster bronze", "service star bronze", "award numeral 3", "hourglass device bronze", "E device navy"]:
    hits = resolve(term)
    print(term, "->", hits[:2])
