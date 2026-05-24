import re
import urllib.request

INDEX = "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index.html"
html = urllib.request.urlopen(
    urllib.request.Request(INDEX, headers={"User-Agent": "MedalBot/1.0"}), timeout=120
).read().decode("utf-8", "replace")

for slug in [
    "correctional-service-canada-citation-for-bravery",
    "correctional-service-canada-commissioners-commendation",
    "sacrifice-medal-sm",
]:
    # link block around slug
    i = html.find(slug)
    if i < 0:
        print(slug, "NOT IN INDEX")
        continue
    block = html[max(0, i - 800) : i + 800]
    imgs = re.findall(r"(/content/dam/[^\"']+\.(?:png|jpg|jpeg))", block, re.I)
    print(f"\n=== {slug} ===")
    for img in dict.fromkeys(imgs):
        print(img)
