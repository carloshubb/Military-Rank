"""
Continue quality build: fix URLs, re-download failed assets, rebuild Excel.
Priority: C device, V/R, oak leaf, stars, numerals.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

from build_quality import (
    DATA_DIR,
    IMG_DIR,
    USER_AGENT,
    build_manifest,
    expand_rows,
    slug,
    write_excel,
    rejection_reason,
)
from build_us_devices import is_blank_image
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = DATA_DIR / "quality_manifest.json"
CACHE_PATH = DATA_DIR / "commons_urls.json"
SAMPLE_DIR = ROOT / "images" / "sample_10"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
DELAY = 4.0


def process_image(data: bytes, max_height: int = 56) -> Image.Image | None:
    if data[:15].strip().lower().startswith(b"<!doctype") or data[:5].lower().startswith(b"<html"):
        return None
    try:
        im = Image.open(BytesIO(data))
    except Exception:
        return None
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    # Allow small device graphics (Commons thumbs can be tiny but valid)
    pixels = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
    opaque = [p for p in pixels if len(p) > 3 and p[3] > 16]
    if len(opaque) < 8:
        return None
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    h = im.height or 1
    if h > max_height:
        r = max_height / h
        im = im.resize((max(1, int(im.width * r)), max_height), Image.Resampling.LANCZOS)
    elif h < 16:
        r = 24 / h
        im = im.resize((max(1, int(im.width * r)), 24), Image.Resampling.LANCZOS)
    return im


def _pick_url(filename: str, url: str | None) -> str | None:
    if not url or "/20px-" in url:
        return None
    low = filename.lower()
    if low.endswith(".svg") and url.lower().endswith(".svg") and "/thumb/" not in url:
        return None
    return url


def commons_resolve(filename: str, cache: dict) -> str | None:
    for k in (filename, filename.replace(" ", "_"), filename.replace("_", " ")):
        url = _pick_url(filename, cache.get(k))
        if url:
            return url
    title = f"File:{filename}"
    params = {
        "action": "query",
        "titles": title,
        "prop": "imageinfo",
        "iiprop": "url|thumburl|mime",
        "iiurlwidth": 960,
    }
    q = urllib.parse.urlencode({**params, "format": "json"})
    time.sleep(1.2)
    try:
        req = urllib.request.Request(f"{COMMONS_API}?{q}", headers={"User-Agent": USER_AGENT})
        data = json.loads(urllib.request.urlopen(req, timeout=90).read())
        for p in data.get("query", {}).get("pages", {}).values():
            info = (p.get("imageinfo") or [None])[0]
            if not info:
                continue
            mime = (info.get("mime") or "").lower()
            if mime == "image/svg+xml" or filename.lower().endswith(".svg"):
                url = info.get("thumburl") or info.get("url")
            else:
                url = info.get("url")
            if url and "/20px-" not in url:
                cache[filename] = url
                return url
    except Exception:
        pass
    return None


def fetch_all_urls(manifest: list, cache: dict) -> None:
    need = sorted({m["file"] for m in manifest if m.get("file")})
    print(f"Resolving URLs for {len(need)} files...")
    for i in range(0, len(need), 6):
        batch = need[i : i + 6]
        titles = "|".join(f"File:{n}" for n in batch)
        q = urllib.parse.urlencode(
            {
                "action": "query",
                "titles": titles,
                "prop": "imageinfo",
                "iiprop": "url|thumburl|mime",
                "iiurlwidth": 960,
                "format": "json",
            }
        )
        time.sleep(DELAY)
        try:
            req = urllib.request.Request(f"{COMMONS_API}?{q}", headers={"User-Agent": USER_AGENT})
            data = json.loads(urllib.request.urlopen(req, timeout=90).read())
            for p in data.get("query", {}).get("pages", {}).values():
                if "missing" in p:
                    continue
                name = p.get("title", "").replace("File:", "")
                info = (p.get("imageinfo") or [None])[0]
                if not info:
                    continue
                mime = (info.get("mime") or "").lower()
                if mime == "image/svg+xml" or name.lower().endswith(".svg"):
                    url = info.get("thumburl") or info.get("url")
                else:
                    url = info.get("url")
                if url:
                    cache[name] = url
                    cache[name.replace("_", " ")] = url
                    print("  URL", name)
        except Exception as e:
            print("  batch error", e)
    CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def try_sample_copy(asset_id: str) -> Path | None:
    p = SAMPLE_DIR / f"{asset_id}.png"
    return p if p.exists() else None


def download_one(row: dict, aid: str, cache: dict, force: bool = False) -> tuple[Path | None, str]:
    file = row.get("file")
    base = row["base"]
    variant = row.get("variant", "")
    reason = rejection_reason(file, base, variant)
    if reason:
        return None, reason
    out = IMG_DIR / f"{aid}.png"
    if out.exists() and not force:
        try:
            im = Image.open(out)
            if not is_blank_image(im.convert("RGBA")):
                return out, "OK"
        except Exception:
            pass

    sample = try_sample_copy(aid)
    if sample:
        import shutil
        IMG_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sample, out)
        return out, "OK"

    if not file:
        return None, "No source file"

    local_subdir = row.get("local_subdir")
    if local_subdir:
        local_src = ROOT / "images" / local_subdir / file
        if local_src.exists():
            import shutil
            from build_quality import process_image as bq_process

            IMG_DIR.mkdir(parents=True, exist_ok=True)
            raw = local_src.read_bytes()
            im = bq_process(raw)
            if im is None:
                shutil.copy2(local_src, out)
            else:
                im.save(out, "PNG")
            return out, "OK"

    url = commons_resolve(file, cache)
    time.sleep(DELAY)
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


def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}

    manifest = build_manifest()
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    fetch_all_urls(manifest, cache)

    rows = expand_rows(manifest)
    by_asset: dict[str, dict] = {}
    for m in manifest:
        aid = slug(f"{m['base']}_{m['variant']}_{m['size']}")
        by_asset[aid] = m

    priority_keys = [
        "c_device",
        "v_device",
        "r_device",
        "oak",
        "star",
        "numeral",
        "arrowhead",
        "hourglass",
        "m_device",
        "berlin",
    ]
    ordered = sorted(
        by_asset.items(),
        key=lambda x: (
            0 if any(p in x[0] for p in priority_keys) else 1,
            x[0],
        ),
    )

    print(f"Downloading {len(ordered)} assets...")
    asset_cache: dict[str, tuple] = {}
    for i, (aid, row) in enumerate(ordered):
        force = any(
            x in aid
            for x in (
                "c_device",
                "v_device",
                "oak_leaf",
                "inch_star",
                "service_star",
                "hourglass",
                "wintered",
                "marksmanship",
                "good_conduct",
            )
        )
        asset_cache[aid] = download_one(row, aid, cache, force=force)
        if (i + 1) % 5 == 0:
            ok = sum(1 for v in asset_cache.values() if v[1] == "OK")
            print(f"  {i+1}/{len(ordered)} OK assets: {ok}")

    paths, statuses = [], []
    for row in rows:
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        p, st = asset_cache.get(aid, (None, "Pending"))
        paths.append(p if st == "OK" else None)
        statuses.append(st)

    ok = sum(1 for s in statuses if s == "OK")
    print(f"OK rows: {ok}/{len(rows)}")
    print(f"PNG files on disk: {len(list(IMG_DIR.glob('*.png')))}")
    saved = write_excel(rows, paths, statuses)
    (DATA_DIR / "quality_missing.txt").write_text(
        "\n".join(f"{r['device']} / {r['service']} — {s}" for r, s in zip(rows, statuses) if s != "OK"),
        encoding="utf-8",
    )
    print(f"Saved {saved}")


if __name__ == "__main__":
    main()
