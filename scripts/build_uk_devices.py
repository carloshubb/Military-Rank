"""
Build UK Award Devices Excel (British Armed Forces — single service column).
Sources: Wikipedia Awards and decorations + Commons device images.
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
from PIL import Image

from build_us_devices import is_blank_image, slug
from uk_device_config import COUNTRY, DEVICE_ENTRIES, SERVICE, SOURCE_PAGE, WIKI_BASE

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
IMG_DIR = ROOT / "images" / "uk_devices"
OUT_XLSX = ROOT / "UK_Award_Devices.xlsx"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "MedalBot/1.0 (medal3 UK devices)"
DOWNLOAD_DELAY = 4.0

CATEGORY_ORDER = {
    "Devices": 0,
    "Commendation devices": 1,
    "Tour numerals": 2,
    "Campaign star clasps": 3,
}


def commons_url(filename: str) -> str | None:
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": f"File:{filename}",
            "prop": "imageinfo",
            "iiprop": "url|thumburl|mime",
            "iiurlwidth": 800,
            "format": "json",
        }
    )
    time.sleep(2.0)
    try:
        req = urllib.request.Request(f"{COMMONS_API}?{q}", headers={"User-Agent": USER_AGENT})
        data = json.loads(urllib.request.urlopen(req, timeout=90).read())
        for p in data.get("query", {}).get("pages", {}).values():
            info = (p.get("imageinfo") or [None])[0]
            if not info:
                continue
            mime = (info.get("mime") or "").lower()
            if mime == "image/svg+xml" or filename.lower().endswith(".svg"):
                return info.get("thumburl") or info.get("url")
            return info.get("url")
    except Exception:
        pass
    return None


def download_bytes(url: str) -> bytes | None:
    time.sleep(DOWNLOAD_DELAY)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        return urllib.request.urlopen(req, timeout=120).read()
    except Exception:
        return None


def process_image_from_pil(im: Image.Image, max_height: int = 56) -> Image.Image | None:
    if is_blank_image(im):
        return None
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    if is_blank_image(im):
        return None
    h = im.height or 1
    if h > max_height:
        r = max_height / h
        im = im.resize((max(1, int(im.width * r)), max_height), Image.Resampling.LANCZOS)
    return im


def device_display(entry: dict) -> str:
    if entry.get("variant"):
        return f"{entry['variant']} ({entry['name']})"
    return entry["name"]


def describe(entry: dict) -> str:
    parts = [f"Category: {entry.get('category', '')}."]
    parts.append(f"UK military award device or clasp: {entry['name']}.")
    if entry.get("variant"):
        parts.append(f"Variant: {entry['variant']}.")
    if entry.get("size"):
        parts.append(f"Size: {entry['size']}.")
    if entry.get("notes"):
        parts.append(entry["notes"])
    parts.append(
        f"Worn by the {SERVICE} (Royal Navy, British Army, and Royal Air Force use the same devices). "
        "See Awards and decorations of the British Armed Forces."
    )
    return " ".join(parts)


def wiki_link(entry: dict) -> str:
    page = entry.get("wiki") or "Awards and decorations of the British Armed Forces"
    return WIKI_BASE + urllib.parse.quote(page.replace(" ", "_"))


def fetch_asset(entry: dict, asset_id: str) -> tuple[Path | None, str]:
    out = IMG_DIR / f"{asset_id}.png"
    fn = entry.get("commons_file")
    if not fn:
        return None, "No source file configured"

    url = commons_url(fn)
    if not url:
        return None, "Commons file not found"

    raw = download_bytes(url)
    if not raw:
        return None, "Download failed"

    if raw[:15].strip().lower().startswith(b"<!doctype") or raw[:5].lower().startswith(b"<html"):
        return None, "Invalid or blank image"

    try:
        im = Image.open(BytesIO(raw)).convert("RGBA")
    except Exception:
        return None, "Invalid or blank image"

    im = process_image_from_pil(im)
    if im is None:
        return None, "Invalid or blank image"

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG")
    return out, "OK"


def write_excel(rows: list, paths: list, statuses: list) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "UK_Devices"
    headers = [
        "Country",
        "Service",
        "Category",
        "Device",
        "Size",
        "Description",
        "Image_Status",
        "Wikipedia",
        "Image",
    ]
    ws.append(headers)
    for c in range(1, 10):
        ws.cell(1, c).font = Font(bold=True)
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 44
    ws.column_dimensions["E"].width = 12
    ws.column_dimensions["F"].width = 58
    ws.column_dimensions["G"].width = 28
    ws.column_dimensions["H"].width = 40

    for i, (row, img, st) in enumerate(zip(rows, paths, statuses), start=2):
        ws.row_dimensions[i].height = 52
        ws.cell(i, 1, row["country"])
        ws.cell(i, 2, row["service"])
        ws.cell(i, 3, row["category"])
        ws.cell(i, 4, row["device"])
        ws.cell(i, 5, row["size"])
        ws.cell(i, 6, row["description"])
        ws.cell(i, 6).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(i, 7, st)
        ws.cell(i, 8, row["wiki"])
        if img and img.exists() and st == "OK":
            ximg = XLImage(str(img))
            scale = min(72 / ximg.width, 48 / ximg.height, 1.0)
            ximg.width = int(ximg.width * scale)
            ximg.height = int(ximg.height * scale)
            ximg.anchor = f"I{i}"
            ws.add_image(ximg)

    for out in (OUT_XLSX, ROOT / "UK_Award_Devices_v2.xlsx"):
        try:
            wb.save(out)
            return out
        except PermissionError:
            continue
    alt = ROOT / "UK_Award_Devices_new.xlsx"
    wb.save(alt)
    return alt


def main():
    rows = []
    for entry in DEVICE_ENTRIES:
        rows.append(
            {
                "country": COUNTRY,
                "service": SERVICE,
                "category": entry.get("category", ""),
                "device": device_display(entry),
                "size": entry.get("size", ""),
                "description": describe(entry),
                "wiki": wiki_link(entry),
                "entry": entry,
            }
        )

    rows.sort(
        key=lambda r: (
            CATEGORY_ORDER.get(r["category"], 99),
            r["device"].lower(),
        )
    )

    paths, statuses = [], []
    for row in rows:
        entry = row.pop("entry")
        aid = slug(f"{entry.get('category')}_{entry['name']}_{entry.get('variant', '')}")
        p, st = fetch_asset(entry, aid)
        paths.append(p if st == "OK" else None)
        statuses.append(st)

    ok = sum(1 for s in statuses if s == "OK")
    print(f"OK: {ok}/{len(rows)}")
    saved = write_excel(rows, paths, statuses)
    print(f"Saved {saved}")
    manifest = [{**e, "device_display": device_display(e)} for e in DEVICE_ENTRIES]
    (DATA_DIR / "uk_devices_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (DATA_DIR / "uk_devices_missing.txt").write_text(
        "\n".join(f"{r['category']} / {r['device']} — {s}" for r, s in zip(rows, statuses) if s != "OK"),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
