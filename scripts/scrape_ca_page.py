"""Scrape one canada.ca device page for title, description snippet, images."""
from __future__ import annotations

import re
import sys
import urllib.request

UA = "MedalBot/1.0"
BASE = "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/"


def scrape(slug: str) -> dict:
    url = BASE + slug + ".html"
    html = urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120
    ).read().decode("utf-8", "replace")
    title_m = re.search(r"<h1[^>]*>([^<]+)</h1>", html, re.I)
    title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else slug
    imgs = []
    for src in re.findall(r'src="([^"]+)"', html):
        if "/dhr/" in src and any(src.lower().endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".webp")):
            if not src.startswith("http"):
                src = "https://www.canada.ca" + src
            imgs.append(src)
    imgs = list(dict.fromkeys(imgs))
    # description paragraph after ## Description
    desc = ""
    dm = re.search(r"<h2[^>]*>Description</h2>\s*<p[^>]*>([^<]+)", html, re.I | re.S)
    if dm:
        desc = re.sub(r"\s+", " ", dm.group(1)).strip()
    return {"slug": slug, "title": title, "url": url, "description": desc, "images": imgs}


if __name__ == "__main__":
    for slug in sys.argv[1:]:
        d = scrape(slug)
        print(d["title"])
        print(d["url"])
        print("desc:", d["description"][:120] if d["description"] else "(none)")
        for img in d["images"]:
            print(" ", img.split("/")[-1])
