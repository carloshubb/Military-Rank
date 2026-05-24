"""Download images for quality build using cached commons_urls + API fallback."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from build_quality import (
    DATA_DIR,
    IMG_DIR,
    DOWNLOAD_DELAY,
    USER_AGENT,
    commons_url,
    download_asset,
    expand_rows,
    build_manifest,
    slug,
)

ROOT = Path(__file__).resolve().parent.parent
URL_CACHE_PATH = DATA_DIR / "commons_urls.json"


def load_url_cache() -> dict:
    cache = {}
    if URL_CACHE_PATH.exists():
        data = json.loads(URL_CACHE_PATH.read_text(encoding="utf-8"))
        for k, v in data.items():
            cache[k] = v
            cache[k.replace(" ", "_")] = v
            cache[k.replace("_", " ")] = v
    return cache


def resolve_url(filename: str, cache: dict) -> str | None:
    for key in (filename, filename.replace(" ", "_"), filename.replace("_", " ")):
        if key in cache:
            return cache[key]
    url = commons_url(filename)
    if url:
        cache[filename] = url
    return url


def download_with_cache(file: str, base: str, variant: str, asset_id: str, cache: dict):
    from build_quality import rejection_reason, process_image
    from io import BytesIO

    reason = rejection_reason(file, base, variant)
    if reason:
        return None, reason
    out = IMG_DIR / f"{asset_id}.png"
    if out.exists():
        return out, "OK"

    url = resolve_url(file, cache)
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


def main():
    # Refresh URL map from HTML + numerals
    import map_commons_from_html
    import merge_numeral_urls

    map_commons_from_html.main()
    merge_numeral_urls.main()

    cache = load_url_cache()
    manifest = json.loads((DATA_DIR / "quality_manifest.json").read_text(encoding="utf-8"))
    rows = expand_rows(manifest)

    by_asset = {}
    for row in rows:
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        by_asset.setdefault(aid, row)

    print(f"Downloading {len(by_asset)} assets...")
    asset_cache = {}
    for i, (aid, row) in enumerate(by_asset.items()):
        asset_cache[aid] = download_with_cache(
            row.get("file"), row["base"], row.get("variant", ""), aid, cache
        )
        if (i + 1) % 5 == 0:
            ok = sum(1 for v in asset_cache.values() if v[1] == "OK")
            print(f"  {i+1}/{len(by_asset)} OK: {ok}")

    URL_CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")

    # Rebuild excel
    paths, statuses = [], []
    for row in rows:
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        p, st = asset_cache.get(aid, (None, "Pending"))
        paths.append(p if st == "OK" else None)
        statuses.append(st)

    from build_quality import write_excel

    ok = sum(1 for s in statuses if s == "OK")
    print(f"OK rows: {ok}/{len(rows)}")
    saved = write_excel(rows, paths, statuses)
    print(f"Saved {saved}")


if __name__ == "__main__":
    main()
