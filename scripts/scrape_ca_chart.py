"""Discover all device pages from Canadian Medals Chart index."""
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

INDEX = "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index.html"
UA = "MedalBot/1.0"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "ca_chart_sections.json"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=120).read().decode("utf-8", "replace")


def extract_section_links(html: str, heading: str) -> list[dict]:
    """Links under a ## heading until next ## of same level."""
    items = []
    # Find section after heading text
    pat = rf"<h2[^>]*>{re.escape(heading)}</h2>(.*?)(?=<h2|$)"
    m = re.search(pat, html, re.I | re.S)
    if not m:
        return items
    block = m.group(1)
    for lm in re.finditer(
        r'<a[^>]+href="([^"]+)"[^>]*>([^<]+)</a>',
        block,
        re.I,
    ):
        href, title = lm.group(1), re.sub(r"\s+", " ", lm.group(2)).strip()
        if "medals-chart-index/" not in href:
            continue
        if not href.startswith("http"):
            href = "https://www.canada.ca" + href
        items.append({"title": title, "url": href})
    return items


def extract_images(html: str) -> list[str]:
    imgs = []
    for src in re.findall(r'src="([^"]+)"', html):
        if "/dhr/medals/" in src or "/caf/dhr/medals/" in src:
            if not src.startswith("http"):
                src = "https://www.canada.ca" + src
            imgs.append(src)
    return list(dict.fromkeys(imgs))


def main():
    html = fetch(INDEX)
    sections = {
        "Insignia": extract_section_links(html, "Insignia"),
        "Departmental Awards": extract_section_links(html, "Departmental Awards"),
        "Memorials": extract_section_links(html, "Memorials"),
    }
    # Also pull thumbnail grid from index (figure links)
    for sec, links in sections.items():
        enriched = []
        for link in links:
            try:
                page = fetch(link["url"])
                link["images"] = extract_images(page)
            except Exception as e:
                link["images"] = []
                link["error"] = str(e)
            enriched.append(link)
        sections[sec] = enriched

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(sections, indent=2, ensure_ascii=False), encoding="utf-8")
    for sec, links in sections.items():
        print(f"\n=== {sec} ({len(links)}) ===")
        for L in links:
            print(f"  {L['title']}")
            print(f"    {L['url']}")
            for img in L.get("images", [])[:3]:
                print(f"    img: {img.split('/')[-1]}")


if __name__ == "__main__":
    main()
