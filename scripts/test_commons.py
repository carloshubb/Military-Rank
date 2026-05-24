import urllib.parse
import urllib.request

COMMONS = "https://commons.wikimedia.org/wiki/Special:FilePath/"
files = [
    "Arrowhead_device.svg",
    "Bronze-service-star-3d.png",
    "Award-star-silver-3d.svg",
    '"C" Device.png',
    '"V" device, brass.svg',
    "Bronze_oak_leaf-3d.svg",
    "Silver_oak_leaf-3d.svg",
    "Award numeral 3.svg",
    "Fleet Marine Force Combat Operation Insignia.svg",
    "Hourglass device bronze.gif",
    "Berlin-airlift-device.png",
    "Battle Effectiveness Award device.svg",
    "Bronze M Device.svg",
    "Nuclear Deterrence Operations 'N' Device.png",
    "Operational Distinguishing Device.png",
    "Good Conduct Loop.jpg",
]
for f in files:
    url = COMMONS + urllib.parse.quote(f.replace(" ", "_"))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "MedalBot/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            print("OK", f, len(r.read()))
    except Exception as e:
        print("FAIL", f, type(e).__name__)
