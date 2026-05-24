"""Build manifest JSON for all Canada chart device sections."""
from __future__ import annotations

import json
import re
import time
import urllib.request
from pathlib import Path

from scrape_ca_page import scrape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "ca_devices_manifest.json"
CA_DAM = "https://www.canada.ca/content/dam/themes/defence/caf/dhr/"
CA_MEDALS = "https://www.canada.ca/content/dam/themes/defence/caf/dhr/medals/"

# Pages with images outside /medals/ or index-only thumbnails
MANUAL_IMAGES = {
    "correctional-service-canada-citation-for-bravery": CA_DAM
    + "correctional_services_canada_commissioners_commendation_bravery_.jpg",
    "correctional-service-canada-commissioners-commendation": CA_DAM
    + "correctional_services_canada_commissioners_commendation_.jpg",
    "sacrifice-medal-sm": CA_MEDALS + "sacrifice-medal-sm-tn.png",
}

INSIGNIA = [
    "mention-dispatches",
    "maple-leaves",
    "shield",
    "numerals",
    "rosette",
]

DEPARTMENTAL = [
    "commander-in-chief-unit-commendation",
    "governor-general-commendation-bravery",
    "vice-regal-commendation",
    "minister-veterans-affairs-commendation",
    "chief-defence-staff-commendation",
    "rcmp-commissioners-commendation",
    "canadian-coast-guard-commissioners-commendation",
    "correctional-service-canada-citation-for-bravery",
    "correctional-service-canada-commissioners-commendation",
    "command-commendation",
    "rcmp-commander-commendation",
    "st-john-chancellors-commendation",
    "st-john-provincial-territorial-commendation",
    "canadian-forces-medallion-distinguished-service",
    "canadian-forces-unit-commendation",
]

MEMORIALS = [
    "memorial-cross",
    "memorial-ribbon",
    "memorial-scroll",
    "memorial-bar",
    "sacrifice-medal-sm",
]


def pick_image(images: list[str], slug: str) -> str | None:
    if not images:
        return None
    scored = []
    for url in images:
        name = url.lower().split("/")[-1]
        score = 0
        if "pennant" in name or "folder" in name or "obverse" in name or "front-600" in name:
            score -= 50
        if "1868" in name or "3393" in name:
            score -= 40
        if "-300" in name or "device" in name or "tn-" in name or "commendation" in name:
            score += 30
        if slug.replace("-", "") in name.replace("-", ""):
            score += 20
        if name.endswith(".png"):
            score += 5
        if "scroll" in slug and "scroll" in name:
            score += 25
        if "memorial-cross" in slug and name == "memorial-cross.jpg":
            score += 40
        if "memorial-ribbon" in slug and "memorial-ribbon.jpg" in name:
            score += 40
        if "sacrifice" in slug and "reverse" in name:
            score += 40
        scored.append((score, url))
    scored.sort(key=lambda x: -x[0])
    return scored[0][1] if scored and scored[0][0] > -10 else images[0]


def expand_entries(slug: str, data: dict, category: str) -> list[dict]:
    title = data["title"]
    page = data["url"]
    img = MANUAL_IMAGES.get(slug) or pick_image(data["images"], slug)
    base = {
        "category": category,
        "name": title,
        "page": page,
        "source_url": img,
        "description_text": data.get("description") or "",
    }
    if slug == "maple-leaves":
        return [
            {**base, "name": "Maple Leaf device", "variant": "Silver", "source_url": f"https://www.canada.ca/content/dam/themes/defence/caf/dhr/medals/maple-leaves-2-300.png", "crop": "silver"},
            {**base, "name": "Maple Leaf device", "variant": "Gold", "source_url": f"https://www.canada.ca/content/dam/themes/defence/caf/dhr/medals/maple-leaves-3-300.png", "crop": "gold"},
            {**base, "name": "Maple Leaf device", "variant": "Red", "source_url": f"https://www.canada.ca/content/dam/themes/defence/caf/dhr/medals/maple-leaves-300.png", "crop": "red"},
        ]
    if slug == "numerals":
        un_img = next((u for u in data["images"] if "numerals-2" in u), img)
        combo = next((u for u in data["images"] if u.endswith("numerals-300.png")), img)
        rows = [
            {**base, "name": "Tour Numeral", "variant": "UN (silver)", "size": "Arabic numeral", "source_url": un_img, "numeral_type": "un"},
            {**base, "name": "Tour Numeral", "variant": "NATO first type (bronze)", "size": "Arabic numeral", "source_url": combo, "numeral_type": "nato1"},
            {**base, "name": "Tour Numeral", "variant": "NATO second type (on clasp plate)", "size": "Arabic numeral", "source_url": combo, "numeral_type": "nato2"},
            {**base, "name": "Tour Numeral", "variant": "MFO (bronze)", "size": "Arabic numeral", "source_url": combo, "numeral_type": "mfo"},
        ]
        return rows
    if slug == "mention-dispatches":
        return [{**base, "name": "Mention in Dispatches insignia", "variant": "", "size": "30 mm × 9 mm"}]
    if slug == "sacrifice-medal-sm":
        return [
            {
                **base,
                "name": "Sacrifice Medal",
                "variant": "Reverse (memorial chart)",
                "source_url": img,
            }
        ]
    return [{**base, "variant": "", "size": ""}]


def main():
    manifest = []
    for category, slugs in [
        ("Insignia", INSIGNIA),
        ("Departmental Awards", DEPARTMENTAL),
        ("Memorials", MEMORIALS),
    ]:
        for slug in slugs:
            time.sleep(1.5)
            try:
                data = scrape(slug)
            except Exception as e:
                print("FAIL", slug, e)
                continue
            manifest.extend(expand_entries(slug, data, category))
            print("OK", slug, "->", len(expand_entries(slug, data, category)), "rows")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(manifest)} rows to {OUT}")


if __name__ == "__main__":
    main()
