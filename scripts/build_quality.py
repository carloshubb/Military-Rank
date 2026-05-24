"""
Quality-first full US Award Devices build.
- Per-device Wikipedia page scrape for variant images
- Device-only Commons files only (image_rules)
- Slow downloads, blank-image QA
- Image_Status column; embed only OK images
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

from bs4 import BeautifulSoup
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font

from build_us_devices import is_blank_image, slug
from device_config import ALL_SERVICES, COUNTRY, DEVICE_ENTRIES, SERVICE_ORDER
from image_rules import MANUAL_ONLY_DEVICES, rejection_reason

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
IMG_DIR = ROOT / "images" / "us_devices_quality"
OUT_XLSX = ROOT / "US_Award_Devices_Quality.xlsx"
WIKI_API = "https://en.wikipedia.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "MedalBot/1.0 (medal3 quality build)"
DOWNLOAD_DELAY = 5.0
PAGE_DELAY = 1.0


def wiki_api(params: dict) -> dict:
    q = urllib.parse.urlencode({**params, "format": "json"})
    req = urllib.request.Request(f"{WIKI_API}?{q}", headers={"User-Agent": USER_AGENT})
    time.sleep(PAGE_DELAY)
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read())


def commons_url(filename: str) -> str | None:
    title = f"File:{filename}"
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": 400,
        }
    )
    req = urllib.request.Request(f"{COMMONS_API}?{q}", headers={"User-Agent": USER_AGENT})
    time.sleep(0.8)
    try:
        data = json.loads(urllib.request.urlopen(req, timeout=90).read())
    except Exception:
        return None
    for p in data.get("query", {}).get("pages", {}).values():
        info = (p.get("imageinfo") or [None])[0]
        if not info:
            continue
        mime = (info.get("mime") or "").lower()
        if mime == "image/svg+xml" or filename.lower().endswith(".svg"):
            url = info.get("thumburl") or info.get("url")
            if url and url.lower().endswith(".svg") and not info.get("thumburl"):
                return None
            return url
        return info.get("url")
    return None


def _scrape_noise(filename: str) -> bool:
    low = filename.lower()
    noise = (
        "medals with",
        "tradoc",
        "funk ",
        "gallery",
        "ribbon.svg",
        "medal ribbon",
        "wearing",
        "general ",
    )
    return any(n in low for n in noise)


def scrape_page_device_files(wiki_title: str, base_name: str) -> list[dict]:
    """Return [{file, label}] from device article tables + infobox."""
    try:
        data = wiki_api({"action": "parse", "page": wiki_title.split("#")[0], "prop": "text"})
        html = data["parse"]["text"]["*"]
    except Exception:
        return []

    found: list[dict] = []
    seen = set()

    # Wikitext table labels (second row after file row)
    wt_data = wiki_api(
        {
            "action": "query",
            "titles": wiki_title.split("#")[0],
            "prop": "revisions",
            "rvprop": "content",
            "rvslots": "main",
        }
    )
    pages = wt_data.get("query", {}).get("pages", {})
    wikitext = ""
    for p in pages.values():
        slots = p.get("revisions", [{}])[0].get("slots", {})
        wikitext = slots.get("main", {}).get("*", "") or p.get("revisions", [{}])[0].get("content", "")

    # Parse appearance table: row of files then row of labels
    for table_block in re.finditer(r"\{\|.*?\|\}", wikitext, re.DOTALL):
        block = table_block.group(0)
        file_rows = re.findall(r"\[\[File:([^\]|]+)", block, re.I)
        if not file_rows:
            continue
        labels = re.findall(r"\|\s*([^|\n\[\]]{2,40})\s*\n", block)
        # filter label-like tokens from row after images
        clean_labels = [
            l.strip()
            for l in labels
            if not l.startswith("[[") and "award" in l.lower() or "device" in l.lower() or re.match(r"^(Bronze|Silver|Gold|Copper)", l, re.I) or re.match(r"^[0-9]", l) or len(l) < 25
        ]
        for i, fn in enumerate(file_rows):
            fn = urllib.parse.unquote(fn.replace("_", " ")).strip()
            if fn.lower() in seen:
                continue
            if rejection_reason(fn, base_name) or _scrape_noise(fn):
                continue
            label = clean_labels[i] if i < len(clean_labels) else fn
            seen.add(fn.lower())
            found.append({"file": fn, "label": label})

    soup = BeautifulSoup(html, "lxml")
    for a in soup.select('a[href^="/wiki/File:"]'):
        href = a.get("href", "")
        fn = urllib.parse.unquote(href.split("/wiki/File:", 1)[-1].replace("_", " "))
        if fn.lower() in seen:
            continue
        if rejection_reason(fn, base_name) or _scrape_noise(fn):
            continue
        label = (a.get("title") or fn).replace("File:", "").strip()
        seen.add(fn.lower())
        found.append({"file": fn, "label": label})

    return found


def variant_display(base: str, variant: str, label: str) -> str:
    if label and label != base and not label.lower().startswith("file:"):
        if base.lower() in label.lower():
            return label
        return f"{label} ({base})" if variant else label
    if variant and variant.isdigit():
        return f"{base} {variant}"
    if variant:
        return f"{variant} {base}".strip()
    return base


def build_manifest() -> list[dict]:
    """One manifest entry per device variant before service expansion."""
    manifest = []
    for entry in DEVICE_ENTRIES:
        base = entry["name"]
        wiki = entry["wiki"]
        sizes = entry["sizes"] or [""]
        services = entry["services"]
        config_files = entry.get("files") or {}
        config_labels = entry.get("labels") or {}

        # Quality build: device_config files are primary (verified device-only names)
        variant_files = dict(config_files)
        variant_labels = {k: config_labels.get(k, k) for k in config_files}

        if not variant_files:
            # Only scrape when config has no files (log for manual)
            scraped = scrape_page_device_files(wiki, base)
            for item in scraped:
                fn = item["file"]
                if rejection_reason(fn, base) or _scrape_noise(fn):
                    continue
                key = fn
                variant_files[key] = fn
                variant_labels[key] = item.get("label", fn)

        variants = list(variant_files.keys()) if variant_files else [""]

        for size in sizes:
            for variant in variants:
                fname = variant_files.get(variant)
                manifest.append(
                    {
                        "base": base,
                        "wiki": wiki,
                        "variant": variant,
                        "size": size,
                        "file": fname,
                        "label": variant_labels.get(variant, variant),
                        "services": services,
                        "local_subdir": entry.get("local_subdir"),
                    }
                )
    return manifest


def describe_row(base: str, variant: str, size: str, service: str, label: str) -> str:
    parts = [f"U.S. military award device: {base}."]
    if variant:
        parts.append(f"Variant: {variant} ({label})." if label != variant else f"Variant: {variant}.")
    if size:
        parts.append(f"Size: {size}.")
    parts.append(
        f"Authorized for wear by the U.S. {service} on qualifying ribbons and medals when regulations allow."
    )
    parts.append(
        "Denotes additional awards, valor, campaign participation, mobilization, or other special criteria per DoD and service regulations."
    )
    return " ".join(parts)


def process_image(data: bytes, max_height: int = 56):
    from PIL import Image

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
    h = im.height
    if h > max_height:
        r = max_height / h
        im = im.resize((max(1, int(im.width * r)), max_height), Image.Resampling.LANCZOS)
    return im


def download_asset(
    file: str,
    base: str,
    variant: str,
    asset_id: str,
    local_subdir: str | None = None,
) -> tuple[Path | None, str]:
    reason = rejection_reason(file, base, variant)
    if reason:
        return None, reason
    if not file:
        return None, "No source file"

    out = IMG_DIR / f"{asset_id}.png"
    if out.exists():
        return out, "OK"

    if local_subdir:
        local_src = ROOT / "images" / local_subdir / file
        if local_src.exists():
            import shutil

            IMG_DIR.mkdir(parents=True, exist_ok=True)
            raw = local_src.read_bytes()
            im = process_image(raw)
            if im is None:
                shutil.copy2(local_src, out)
            else:
                im.save(out, "PNG")
            return out, "OK"

    url = commons_url(file)
    time.sleep(DOWNLOAD_DELAY)
    if not url:
        return None, "Commons file not found"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        raw = urllib.request.urlopen(req, timeout=90).read()
    except Exception as e:
        return None, f"Download failed: {e}"

    im = process_image(raw)
    if im is None:
        return None, "Invalid or blank image"
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG")
    return out, "OK"


def expand_rows(manifest: list[dict]) -> list[dict]:
    rows = []
    svc_rank = {s: i for i, s in enumerate(SERVICE_ORDER)}
    for m in manifest:
        for service in m["services"]:
            if service not in SERVICE_ORDER:
                continue
            display = variant_display(m["base"], m["variant"], m["label"])
            rows.append(
                {
                    "country": COUNTRY,
                    "service": service,
                    "device": display,
                    "size": m["size"],
                    "description": describe_row(
                        m["base"], m["variant"], m["size"], service, m["label"]
                    ),
                    "wiki": m["wiki"],
                    "file": m["file"],
                    "variant": m["variant"],
                    "base": m["base"],
                    "local_subdir": m.get("local_subdir"),
                }
            )
    rows.sort(
        key=lambda r: (
            svc_rank.get(r["service"], 99),
            r["device"].lower(),
            r["size"],
            str(r["variant"]),
        )
    )
    return rows


def write_excel(rows: list, paths: list, statuses: list) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "US_Devices"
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
    ws.column_dimensions["C"].width = 36
    ws.column_dimensions["D"].width = 10
    ws.column_dimensions["E"].width = 55
    ws.column_dimensions["F"].width = 28
    ws.column_dimensions["G"].width = 38

    for i, (row, img, st) in enumerate(zip(rows, paths, statuses), start=2):
        ws.row_dimensions[i].height = 52
        ws.cell(i, 1, row["country"])
        ws.cell(i, 2, row["service"])
        ws.cell(i, 3, row["device"])
        ws.cell(i, 4, row["size"])
        ws.cell(i, 5, row["description"])
        ws.cell(i, 5).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(i, 6, st)
        wiki_url = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(
            row["wiki"].split("#")[0].replace(" ", "_")
        )
        ws.cell(i, 7, wiki_url)
        if img and img.exists() and st == "OK":
            ximg = XLImage(str(img))
            scale = min(72 / ximg.width, 48 / ximg.height, 1.0)
            ximg.width = int(ximg.width * scale)
            ximg.height = int(ximg.height * scale)
            ximg.anchor = f"H{i}"
            ws.add_image(ximg)

    for out in (OUT_XLSX, ROOT / "US_Award_Devices.xlsx"):
        try:
            wb.save(out)
            return out
        except PermissionError:
            continue
    for alt in (
        ROOT / "US_Award_Devices_Quality_v3.xlsx",
        ROOT / "US_Award_Devices_Quality_new.xlsx",
    ):
        try:
            wb.save(alt)
            return alt
        except PermissionError:
            continue
    alt = ROOT / f"US_Award_Devices_Quality_{int(time.time())}.xlsx"
    wb.save(alt)
    return alt


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    print("Building manifest (scraping device pages)...")
    manifest = build_manifest()
    (DATA_DIR / "quality_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Manifest variants: {len(manifest)}")

    rows = expand_rows(manifest)
    print(f"Expanded rows: {len(rows)}")

    asset_cache: dict[str, tuple] = {}
    by_asset: dict[str, dict] = {}
    for m in manifest:
        aid = slug(f"{m['base']}_{m['variant']}_{m['size']}")
        by_asset.setdefault(aid, m)

    print(f"Unique assets to download: {len(by_asset)}")
    for i, (aid, row) in enumerate(by_asset.items()):
        if aid not in asset_cache:
            asset_cache[aid] = download_asset(
                row.get("file"),
                row["base"],
                row.get("variant", ""),
                aid,
                row.get("local_subdir"),
            )
        if (i + 1) % 10 == 0:
            ok = sum(1 for v in asset_cache.values() if v[1] == "OK")
            print(f"  progress {i+1}/{len(by_asset)} OK assets: {ok}")

    paths, statuses = [], []
    for row in rows:
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        p, st = asset_cache.get(aid, (None, "Pending"))
        paths.append(p if st == "OK" else None)
        statuses.append(st)

    ok_rows = sum(1 for s in statuses if s == "OK")
    print(f"Rows with OK images: {ok_rows}/{len(rows)}")

    saved = write_excel(rows, paths, statuses)
    (DATA_DIR / "quality_rows.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    missing = [
        f"{r['device']} / {r['service']} — {s}"
        for r, s in zip(rows, statuses)
        if s != "OK"
    ]
    (DATA_DIR / "quality_missing.txt").write_text("\n".join(missing), encoding="utf-8")
    print(f"Saved: {saved}")


if __name__ == "__main__":
    main()
