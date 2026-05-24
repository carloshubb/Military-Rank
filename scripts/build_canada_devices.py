"""
Build Canada Award Devices Excel — full Insignia, Departmental Awards, Memorials sections.
Sources: official DND canada.ca pages (per-device detail pages from Medals Chart).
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

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MANIFEST_PATH = DATA_DIR / "ca_devices_manifest.json"
IMG_DIR = ROOT / "images" / "ca_devices"
OUT_XLSX = ROOT / "CA_Award_Devices.xlsx"
USER_AGENT = "MedalBot/1.0 (medal3 Canada devices)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
DOWNLOAD_DELAY = 2.0
COUNTRY = "Canada"
SERVICE = "Canadian Armed Forces"
BASE_CHART = (
    "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index.html"
)

CATEGORY_ORDER = {"Insignia": 0, "Departmental Awards": 1, "Memorials": 2}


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


def split_maple_leaves(im: Image.Image) -> dict[str, Image.Image]:
    im = im.convert("RGBA")
    w, h = im.size
    if w < 120:
        return {}
    third = w // 3
    return {
        "silver": im.crop((0, 0, third, h)),
        "gold": im.crop((third, 0, 2 * third, h)),
        "red": im.crop((2 * third, 0, w, h)),
    }


def crop_maple(im: Image.Image, kind: str) -> Image.Image | None:
    parts = split_maple_leaves(im)
    if parts:
        return parts.get(kind)
    return im


def download_bytes(url: str) -> bytes | None:
    time.sleep(DOWNLOAD_DELAY)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        return urllib.request.urlopen(req, timeout=120).read()
    except Exception:
        return None


def commons_url(filename: str) -> str | None:
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": f"File:{filename}",
            "prop": "imageinfo",
            "iiprop": "url",
            "format": "json",
        }
    )
    time.sleep(1.0)
    try:
        req = urllib.request.Request(f"{COMMONS_API}?{q}", headers={"User-Agent": USER_AGENT})
        data = json.loads(urllib.request.urlopen(req, timeout=90).read())
        for p in data.get("query", {}).get("pages", {}).values():
            info = (p.get("imageinfo") or [None])[0]
            if info and info.get("url"):
                return info["url"]
    except Exception:
        pass
    return None


def describe(entry: dict) -> str:
    cat = entry.get("category", "")
    parts = []
    if cat:
        parts.append(f"Category: {cat}.")
    parts.append(f"Canadian military honour device or insignia: {entry['name']}.")
    if entry.get("variant"):
        parts.append(f"Variant: {entry['variant']}.")
    if entry.get("size"):
        parts.append(f"Size: {entry['size']}.")
    if entry.get("description_text"):
        parts.append(entry["description_text"])
    parts.append(
        f"Authorized for the {SERVICE} per the Canadian Medals Chart and DND honours policy."
    )
    return " ".join(parts)


def device_display(entry: dict) -> str:
    if entry.get("variant"):
        return f"{entry['variant']} ({entry['name']})"
    return entry["name"]


def fetch_asset(entry: dict, asset_id: str, force: bool = False) -> tuple[Path | None, str]:
    out = IMG_DIR / f"{asset_id}.png"
    if out.exists() and not force:
        try:
            if not is_blank_image(Image.open(out).convert("RGBA")):
                return out, "OK"
        except Exception:
            pass

    url = entry.get("source_url")
    commons = entry.get("commons_file")
    raw = None
    if url:
        raw = download_bytes(url)
    elif commons:
        cu = commons_url(commons)
        if cu:
            raw = download_bytes(cu)

    if not raw:
        return None, "Source image not found"

    try:
        im = Image.open(BytesIO(raw)).convert("RGBA")
    except Exception:
        return None, "Invalid or blank image"

    crop = entry.get("crop")
    if crop:
        leaf = crop_maple(im, crop)
        if leaf is None:
            return None, "Could not isolate device from source image"
        im = leaf

    im = process_image_from_pil(im)
    if im is None:
        return None, "Invalid or blank image"

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG")
    return out, "OK"


def write_excel(rows: list, paths: list, statuses: list) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "CA_Devices"
    headers = [
        "Country",
        "Service",
        "Category",
        "Device",
        "Size",
        "Description",
        "Image_Status",
        "Source",
        "Image",
    ]
    ws.append(headers)
    for c in range(1, 10):
        ws.cell(1, c).font = Font(bold=True)
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 42
    ws.column_dimensions["E"].width = 14
    ws.column_dimensions["F"].width = 58
    ws.column_dimensions["G"].width = 28
    ws.column_dimensions["H"].width = 42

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
        ws.cell(i, 8, row["source"])
        if img and img.exists() and st == "OK":
            ximg = XLImage(str(img))
            scale = min(72 / ximg.width, 48 / ximg.height, 1.0)
            ximg.width = int(ximg.width * scale)
            ximg.height = int(ximg.height * scale)
            ximg.anchor = f"I{i}"
            ws.add_image(ximg)

    for out in (OUT_XLSX, ROOT / "CA_Award_Devices_v2.xlsx"):
        try:
            wb.save(out)
            return out
        except PermissionError:
            continue
    alt = ROOT / "CA_Award_Devices_new.xlsx"
    wb.save(alt)
    return alt


def load_manifest() -> list[dict]:
    if not MANIFEST_PATH.exists():
        from build_ca_manifest import main as build_manifest

        build_manifest()
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def main():
    manifest = load_manifest()
    rows = []
    for entry in manifest:
        rows.append(
            {
                "country": COUNTRY,
                "service": SERVICE,
                "category": entry.get("category", ""),
                "device": device_display(entry),
                "size": entry.get("size", ""),
                "description": describe(entry),
                "source": entry.get("page") or BASE_CHART,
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
        aid = slug(
            f"{entry.get('category','')}_{entry['name']}_{entry.get('variant','')}_{entry.get('size','')}"
        )
        p, st = fetch_asset(entry, aid, force=True)
        paths.append(p if st == "OK" else None)
        statuses.append(st)

    ok = sum(1 for s in statuses if s == "OK")
    print(f"OK: {ok}/{len(rows)}")
    saved = write_excel(rows, paths, statuses)
    print(f"Saved {saved}")
    (DATA_DIR / "ca_devices_missing.txt").write_text(
        "\n".join(f"{r['category']} / {r['device']} — {s}" for r, s in zip(rows, statuses) if s != "OK"),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
