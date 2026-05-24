"""
Download 10 verified device-only images + sample Excel for client review.
Sources: individual device Wikipedia articles / known Commons device files.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font

from build_us_devices import (
    COUNTRY,
    SERVICE_ORDER,
    is_blank_image,
    process_image,
    slug,
)
from image_rules import rejection_reason

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images" / "sample_10"
OUT_XLSX = ROOT / "US_Award_Devices_Sample_10.xlsx"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "MedalBot/1.0 (medal3 sample; contact local)"

# 10 rows: device-only Commons files (NOT ribbons, NOT MarksmanDevice.jpg)
SAMPLE = [
    {
        "device": 'Bronze "C" device',
        "size": "1/4 inch",
        "service": "Army",
        "file": "Ribbon_Device_C_Bronze.png",
        "wiki": "https://en.wikipedia.org/wiki/%22C%22_device",
        "description": "Bronze letter C (1st combat award). Device-only graphic from the U.S. \"C\" device article.",
    },
    {
        "device": 'Bronze "V" device',
        "size": "",
        "service": "Army",
        "file": '"V" device, brass.svg',
        "wiki": "https://en.wikipedia.org/wiki/%22V%22_device",
        "description": "Bronze V device for valor on qualifying U.S. military ribbons.",
    },
    {
        "device": '"R" device',
        "size": "1/4 inch",
        "service": "Air Force",
        "file": "'R' Device.png",
        "wiki": "https://en.wikipedia.org/wiki/%22R%22_device",
        "description": "Bronze R device for remote impact on combat operations.",
    },
    {
        "device": "Bronze oak leaf cluster",
        "size": "5/16 inch",
        "service": "Navy",
        "file": "Bronze_oak_leaf-3d.svg",
        "wiki": "https://en.wikipedia.org/wiki/Oak_leaf_cluster",
        "description": "Bronze oak leaf cluster indicating additional U.S. award.",
    },
    {
        "device": "Silver oak leaf cluster",
        "size": "5/16 inch",
        "service": "Marines",
        "file": "Silver_oakleaf-3d.svg",
        "wiki": "https://en.wikipedia.org/wiki/Oak_leaf_cluster",
        "description": "Silver oak leaf cluster indicating additional U.S. awards.",
    },
    {
        "device": "Bronze service star",
        "size": "3/16 inch",
        "service": "Army",
        "file": "Ribbonstar-bronze.svg",
        "wiki": "https://en.wikipedia.org/wiki/Service_star",
        "description": "Bronze service/campaign star worn on U.S. ribbons.",
    },
    {
        "device": "Arrowhead device",
        "size": "",
        "service": "Army",
        "file": "Arrowhead_device.svg",
        "wiki": "https://en.wikipedia.org/wiki/Arrowhead_device",
        "description": "Arrowhead for parachute jump or amphibious assault on U.S. ribbons.",
    },
    {
        "device": '"M" Device',
        "size": "",
        "service": "Army",
        "file": "Bronze_M_Device.svg",
        "wiki": "https://en.wikipedia.org/wiki/Mobilization_device",
        "description": "Bronze M device for mobilization on the Armed Forces Reserve Medal.",
    },
    {
        "device": "Award numeral 3",
        "size": "",
        "service": "Navy",
        "file": "Award numeral 3.svg",
        "wiki": "https://en.wikipedia.org/wiki/Award_numerals",
        "description": "Bronze numeral 3 for strike/flight or award count on U.S. ribbons.",
    },
    {
        "device": "Operational Distinguishing Device",
        "size": "",
        "service": "Coast Guard",
        "file": "Operational_Distinguishing_Device.png",
        "wiki": "https://en.wikipedia.org/wiki/Operational_Distinguishing_Device",
        "description": "Coast Guard Operational Distinguishing Device (silver O).",
    },
]


def commons_direct_url(filename: str) -> str | None:
    """Full file URL for raster; rendered PNG thumb for SVG."""
    title = f"File:{filename}"
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": 320,
            "format": "json",
        }
    )
    req = urllib.request.Request(f"{COMMONS_API}?{q}", headers={"User-Agent": USER_AGENT})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    for p in data.get("query", {}).get("pages", {}).values():
        info = (p.get("imageinfo") or [None])[0]
        if not info:
            continue
        mime = (info.get("mime") or "").lower()
        if mime == "image/svg+xml" or filename.lower().endswith(".svg"):
            # Commons renders SVG to PNG for iiurlwidth
            thumb = info.get("thumburl")
            if thumb:
                return thumb
        if info.get("url"):
            return info["url"]
    return None


def download_device(entry: dict) -> Path | None:
    reason = rejection_reason(entry["file"], entry["device"])
    if reason:
        print(f"SKIP {entry['device']}: {reason}")
        return None

    url = commons_direct_url(entry["file"])
    time.sleep(5)
    if not url:
        print(f"FAIL no URL: {entry['file']}")
        return None

    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        raw = urllib.request.urlopen(req, timeout=90).read()
    except Exception as e:
        print(f"FAIL download {entry['file']}: {e}")
        return None

    im = process_image(raw, max_height=56)
    if im is None:
        print(f"FAIL blank/invalid: {entry['file']}")
        return None

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    out = IMG_DIR / f"{slug(entry['device'])}.png"
    im.save(out, "PNG")
    print(f"OK {entry['device']} -> {out.name}")
    return out


def write_sample_excel(rows: list, paths: list[Path | None]):
    wb = Workbook()
    ws = wb.active
    ws.title = "Sample_10"
    headers = [
        "Country",
        "Service",
        "Device",
        "Size",
        "Description",
        "Image_Status",
        "Wikipedia",
        "Image",
    ]
    ws.append(headers)
    for c in range(1, 9):
        ws.cell(1, c).font = Font(bold=True)
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 28
    ws.column_dimensions["D"].width = 10
    ws.column_dimensions["E"].width = 48
    ws.column_dimensions["F"].width = 8
    ws.column_dimensions["G"].width = 42

    for i, (entry, img) in enumerate(zip(rows, paths), start=2):
        ws.row_dimensions[i].height = 52
        ws.cell(i, 1, COUNTRY)
        ws.cell(i, 2, entry["service"])
        ws.cell(i, 3, entry["device"])
        ws.cell(i, 4, entry["size"])
        ws.cell(i, 5, entry["description"])
        ws.cell(i, 5).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(i, 6, "OK" if img else "Failed")
        ws.cell(i, 7, entry["wiki"])
        if img and img.exists():
            ximg = XLImage(str(img))
            scale = min(72 / ximg.width, 48 / ximg.height, 1.0)
            ximg.width = int(ximg.width * scale)
            ximg.height = int(ximg.height * scale)
            ximg.anchor = f"H{i}"
            ws.add_image(ximg)

    try:
        wb.save(OUT_XLSX)
    except PermissionError:
        alt = ROOT / "US_Award_Devices_Sample_10_new.xlsx"
        wb.save(alt)
        print(f"Saved (alt): {alt}")
        return
    print(f"Saved: {OUT_XLSX}")


def main():
    # Remove wrong marksmanship / ribbon samples
    old = ROOT / "images" / "us_devices" / "marksmanship_device_expert.png"
    if old.exists():
        old.unlink()
        print("Removed wrong marksmanship_device_expert.png")

    paths = []
    for entry in SAMPLE:
        paths.append(download_device(entry))

    ok = sum(1 for p in paths if p)
    print(f"\nDownloaded {ok}/10 device-only images")
    write_sample_excel(SAMPLE, paths)


if __name__ == "__main__":
    main()
