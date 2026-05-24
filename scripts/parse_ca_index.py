import re
import urllib.request

url = "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index.html"
html = urllib.request.urlopen(
    urllib.request.Request(url, headers={"User-Agent": "MedalBot/1.0"}), timeout=120
).read().decode("utf-8", "replace")

for kw in ["Insignia", "numeral", "rosette", "Memorials", "Departmental"]:
    print(kw, html.find(kw))

links = re.findall(r'href="([^"]*medals-chart-index/[^"]+)"', html)
seen = set()
for h in sorted(set(links)):
    if h in seen:
        continue
    seen.add(h)
    low = h.lower()
    if any(
        x in low
        for x in (
            "mention",
            "maple",
            "shield",
            "numeral",
            "rosette",
            "memorial",
            "commendation",
            "cross",
            "scroll",
            "medallion",
            "unit-commendation",
        )
    ):
        print(h)

# figure captions near insignia
for m in re.finditer(r"medals-chart-index/([a-z0-9-]+)\.html", html):
    slug = m.group(1)
    if slug not in ("medals-chart-index",) and len(slug) < 60:
        pass

all_slugs = sorted(set(re.findall(r"medals-chart-index/([a-z0-9-]+)\.html", html)))
print("\nAll slugs count:", len(all_slugs))
for s in all_slugs:
    if any(
        x in s
        for x in (
            "mention",
            "maple",
            "shield",
            "numeral",
            "rosette",
            "memorial",
            "commendation",
            "cross",
            "scroll",
            "medallion",
            "sacrifice",
            "chief",
            "governor",
            "vice-regal",
            "minister",
            "rcmp",
            "coast-guard-commissioner",
            "correctional",
            "command-commendation",
            "st-john",
        )
    ):
        print(" ", s)
