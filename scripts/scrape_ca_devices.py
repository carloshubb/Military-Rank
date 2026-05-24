"""Scrape canada.ca device pages for image URLs."""
import re
import urllib.request

UA = "MedalBot/1.0"
PAGES = {
    "maple-leaves": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/maple-leaves.html",
    "shield": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/shield.html",
    "mention-dispatches": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/mention-dispatches.html",
    "cd": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/canadian-forces-decoration-cd.html",
}

for name, url in PAGES.items():
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    imgs = re.findall(r'src="([^"]+)"', html)
    print("===", name, "===")
    for i in imgs:
        if any(x in i.lower() for x in (".jpg", ".jpeg", ".png", ".webp", "/medals/", "device")):
            print(i)
