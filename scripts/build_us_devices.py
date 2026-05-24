"""
Build US Award Devices Excel (ranks-sheet style) with embedded transparent PNGs.
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

from PIL import Image
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font

from device_config import ALL_SERVICES, COUNTRY, DEVICE_ENTRIES, SERVICE_ORDER
from image_rules import is_allowed_source, rejection_reason

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
IMG_DIR = ROOT / "images" / "us_devices"
OUT_XLSX = ROOT / "US_Award_Devices.xlsx"
OUT_XLSX_ALT = ROOT / "US_Award_Devices_v2.xlsx"

USER_AGENT = "MedalBot/1.0 (medal3; educational catalog)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
WIKI_API = "https://en.wikipedia.org/w/api.php"
FILE_URL_CACHE: dict[str, str] = {}


def slug(s: str) -> str:
    s = s.replace("/", "_").replace("\\", "_").lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"[-\s]+", "_", s).strip("_")[:80]


def load_static_urls() -> None:
    path = DATA_DIR / "commons_urls.json"
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    for name, url in data.items():
        FILE_URL_CACHE[name] = url


def _filename_keys(filename: str) -> list[str]:
    """Exact match keys only (no fuzzy/substring matching)."""
    keys = [filename, filename.replace(" ", "_"), filename.replace("_", " ")]
    return list(dict.fromkeys(keys))


def resolve_file_url(filename: str) -> str | None:
    if not filename:
        return None
    for key in _filename_keys(filename):
        if key in FILE_URL_CACHE:
            return FILE_URL_CACHE[key]
    return commons_file_url(filename)


def commons_file_url(filename: str) -> str | None:
    if filename in FILE_URL_CACHE:
        return FILE_URL_CACHE[filename]
    title = filename if filename.startswith("File:") else f"File:{filename}"
    data = api_get(
        {
            "action": "query",
            "titles": title,
            "prop": "imageinfo",
            "iiprop": "url",
        },
        api=COMMONS_API,
    )
    for p in data.get("query", {}).get("pages", {}).values():
        info = (p.get("imageinfo") or [None])[0]
        if info and info.get("url"):
            FILE_URL_CACHE[filename] = info["url"]
            return info["url"]
    return None


def api_get(params: dict, retries: int = 5, api: str = WIKI_API) -> dict:
    q = urllib.parse.urlencode({**params, "format": "json"})
    req = urllib.request.Request(f"{api}?{q}", headers={"User-Agent": USER_AGENT})
    for attempt in range(retries):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(2 ** (attempt + 2))
                continue
            raise
    raise RuntimeError("api_get failed")


def download_commons_file(filename: str) -> bytes | None:
    url = resolve_file_url(filename)
    if not url:
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read()
    except Exception:
        return None


WIKI_IMAGE_CACHE_PATH = DATA_DIR / "wiki_image_cache.json"


def load_wiki_cache() -> dict:
    if WIKI_IMAGE_CACHE_PATH.exists():
        return json.loads(WIKI_IMAGE_CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def save_wiki_cache(cache: dict) -> None:
    WIKI_IMAGE_CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")


def prefetch_wiki_images(titles: list[str], cache: dict) -> None:
    need = [t for t in sorted(set(titles)) if t and t not in cache]
    for i in range(0, len(need), 40):
        batch = need[i : i + 40]
        data = api_get(
            {
                "action": "query",
                "titles": "|".join(batch),
                "prop": "pageimages",
                "piprop": "name",
            }
        )
        for p in data.get("query", {}).get("pages", {}).values():
            title = p.get("title", "")
            cache[title] = p.get("pageimage")
        time.sleep(1.0)
    save_wiki_cache(cache)


def wiki_page_image(title: str, cache: dict) -> str | None:
    if title in cache:
        return cache[title]
    prefetch_wiki_images([title], cache)
    return cache.get(title)


def is_blank_image(im: Image.Image) -> bool:
    """Reject empty, solid white, or nearly uniform images."""
    im = im.convert("RGBA")
    pixels = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
    if len(pixels) < 10:
        return True
    non_transparent = [p for p in pixels if p[3] > 16]
    if len(non_transparent) < max(20, len(pixels) * 0.02):
        return True
    # >92% of opaque pixels are near-white
    whiteish = sum(1 for p in non_transparent if p[0] > 240 and p[1] > 240 and p[2] > 240)
    if non_transparent and whiteish / len(non_transparent) > 0.92:
        return True
    return False


def process_image(data: bytes, max_height: int = 56) -> Image.Image | None:
    try:
        im = Image.open(BytesIO(data))
    except Exception:
        return None
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    if is_blank_image(im):
        return None
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    if is_blank_image(im):
        return None
    # Scale to ranks-style height
    h = im.height
    if h > max_height:
        ratio = max_height / h
        im = im.resize((max(1, int(im.width * ratio)), max_height), Image.Resampling.LANCZOS)
    elif h < 20 and h > 0:
        ratio = 28 / h
        im = im.resize((max(1, int(im.width * ratio)), 28), Image.Resampling.LANCZOS)
    return im


def describe(device: str, variant: str, size: str, service: str) -> str:
    parts = [
        f"U.S. military award device: {device}.",
    ]
    if variant:
        parts.append(f"Variant: {variant}.")
    if size:
        parts.append(f"Size: {size}.")
    parts.append(f"Authorized for wear by the U.S. {service} when regulations permit on qualifying ribbons or medals.")
    parts.append(
        "Denotes additional awards, valor, campaign participation, mobilization, or other criteria per DoD and service instructions."
    )
    return " ".join(parts)


def expand_rows():
    rows = []
    for entry in DEVICE_ENTRIES:
        sizes = entry["sizes"] or [""]
        variants = entry["variants"] or [""]
        services = entry["services"]
        file_map = entry.get("files") or {}

        for service in services:
            if service not in SERVICE_ORDER:
                continue
            for size in sizes:
                for variant in variants:
                    display_name = entry["name"]
                    if variant and variant.isdigit():
                        display_name = f"{entry['name']} {variant}"
                    elif variant:
                        display_name = f"{variant} {entry['name']}".strip()

                    fname = file_map.get(variant) or file_map.get("") or None

                    reason = rejection_reason(fname, entry["name"], variant)
                    rows.append(
                        {
                            "country": COUNTRY,
                            "service": service,
                            "device": display_name,
                            "size": size,
                            "description": describe(entry["name"], variant, size, service),
                            "wiki": entry["wiki"],
                            "file": fname if not reason else None,
                            "variant": variant,
                            "base": entry["name"],
                            "image_status": reason or "Pending",
                        }
                    )
    # Sort: US only, service order, device name, size, variant
    svc_rank = {s: i for i, s in enumerate(SERVICE_ORDER)}
    rows.sort(
        key=lambda r: (
            r["service"] not in svc_rank,
            svc_rank.get(r["service"], 99),
            r["device"].lower(),
            r["size"],
            str(r["variant"]),
        )
    )
    return rows


def resolve_image(row: dict, img_cache: dict, wiki_cache: dict) -> tuple[Path | None, str]:
    asset_id = slug(f"{row['base']}_{row['variant']}_{row['size']}")
    if asset_id in img_cache:
        return img_cache[asset_id]

    reason = rejection_reason(row.get("file"), row["base"], row.get("variant", ""))
    if reason:
        img_cache[asset_id] = (None, reason)
        return None, reason

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    out_path = IMG_DIR / f"{asset_id}.png"

    if out_path.exists():
        img_cache[asset_id] = (out_path, "OK")
        return out_path, "OK"

    fname = row.get("file")
    if not fname or not is_allowed_source(fname, row["base"], row.get("variant", "")):
        status = reason or "Needs manual image"
        img_cache[asset_id] = (None, status)
        return None, status

    raw = download_commons_file(fname)
    time.sleep(0.5)

    if not raw:
        img_cache[asset_id] = (None, "Download failed — retry later")
        return None, "Download failed — retry later"

    im = process_image(raw)
    if im is None:
        img_cache[asset_id] = (None, "Invalid/blank image — needs manual image")
        return None, "Invalid/blank image — needs manual image"

    try:
        im.save(out_path, "PNG")
        img_cache[asset_id] = (out_path, "OK")
        return out_path, "OK"
    except Exception:
        img_cache[asset_id] = (None, "Processing failed")
        return None, "Processing failed"


def write_excel(rows: list, image_paths: list, image_statuses: list):
    wb = Workbook()
    ws = wb.active
    ws.title = "US_Devices"
    headers = ["Country", "Service", "Device", "Size", "Description", "Image_Status", "Image"]
    ws.append(headers)
    for c in range(1, 8):
        ws.cell(1, c).font = Font(bold=True)

    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 42
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 60
    ws.column_dimensions["F"].width = 36
    ws.column_dimensions["G"].width = 10

    for i, (row, img_path, status) in enumerate(
        zip(rows, image_paths, image_statuses), start=2
    ):
        ws.row_dimensions[i].height = 49.5
        ws.cell(i, 1, row["country"])
        ws.cell(i, 2, row["service"])
        ws.cell(i, 3, row["device"])
        ws.cell(i, 4, row["size"])
        ws.cell(i, 5, row["description"])
        ws.cell(i, 5).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(i, 6, status)
        if img_path and img_path.exists() and status == "OK":
            ximg = XLImage(str(img_path))
            # Fit in column F (~72px wide)
            scale = min(72 / ximg.width, 48 / ximg.height, 1.0)
            ximg.width = int(ximg.width * scale)
            ximg.height = int(ximg.height * scale)
            ximg.anchor = f"G{i}"
            ws.add_image(ximg)

    out = OUT_XLSX
    try:
        wb.save(out)
    except PermissionError:
        out = OUT_XLSX_ALT
        wb.save(out)
    return out


def prefetch_commons_files(filenames: list[str]) -> None:
    need = [f for f in sorted(set(filenames)) if f and f not in FILE_URL_CACHE]
    for i in range(0, len(need), 30):
        batch = need[i : i + 30]
        titles = "|".join(f"File:{n}" for n in batch)
        try:
            data = api_get(
                {"action": "query", "titles": titles, "prop": "imageinfo", "iiprop": "url"},
                api=COMMONS_API,
            )
            for p in data.get("query", {}).get("pages", {}).values():
                info = (p.get("imageinfo") or [None])[0]
                if info and info.get("url"):
                    title = p.get("title", "").replace("File:", "")
                    FILE_URL_CACHE[title] = info["url"]
        except Exception:
            pass
        time.sleep(1.2)


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    load_static_urls()
    rows = expand_rows()
    print(f"Expanded to {len(rows)} rows")

    img_cache: dict = {}
    # Resolve each unique visual once, then reuse for all service rows
    by_asset: dict[str, dict] = {}
    for row in rows:
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        by_asset.setdefault(aid, row)
    print(f"Unique assets to download: {len(by_asset)}")
    wiki_cache = {}
    for idx, (aid, row) in enumerate(by_asset.items()):
        resolve_image(row, img_cache, wiki_cache)
        if (idx + 1) % 20 == 0:
            print(f"  assets {idx+1}/{len(by_asset)}")

    paths = []
    statuses = []
    missing = []
    manual = []
    for row in rows:
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        cached = img_cache.get(aid, (None, row.get("image_status", "Pending")))
        p, st = cached if isinstance(cached, tuple) else (cached, "OK" if cached else "Pending")
        paths.append(p if st == "OK" else None)
        statuses.append(st)
        if st != "OK":
            line = f"{row['device']} / {row['service']} — {st}"
            missing.append(line)
            if "manual" in st.lower() or "no isolated" in st.lower():
                manual.append(line)

    got = sum(1 for p in paths if p)
    print(f"Images embedded (OK only): {got}/{len(rows)}")
    (DATA_DIR / "missing_images.txt").write_text("\n".join(missing), encoding="utf-8")
    (DATA_DIR / "needs_manual_image.txt").write_text("\n".join(sorted(set(manual))), encoding="utf-8")
    print(f"Missing: {len(missing)} | Manual: {len(set(manual))}")

    saved = write_excel(rows, paths, statuses)
    (DATA_DIR / "devices_rows.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Saved {saved}")


if __name__ == "__main__":
    main()
