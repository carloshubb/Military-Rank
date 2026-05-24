"""Download device PNGs with slow rate (run after Wikimedia cooldown)."""
import json
import time
import urllib.request
from pathlib import Path

from build_us_devices import (
    IMG_DIR,
    expand_rows,
    load_static_urls,
    process_image,
    resolve_file_url,
    slug,
)
from image_rules import is_allowed_source, rejection_reason
from device_config import DEVICE_ENTRIES

DELAY_SEC = 8


def main():
    load_static_urls()
    by_asset = {}
    for row in expand_rows():
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        if aid not in by_asset:
            by_asset[aid] = row

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    ok = fail = 0
    for i, (aid, row) in enumerate(by_asset.items()):
        out = IMG_DIR / f"{aid}.png"
        if out.exists():
            ok += 1
            continue
        fname = row.get("file")
        reason = rejection_reason(fname, row["base"], row.get("variant", ""))
        if reason:
            print(f"SKIP {aid} {reason[:50]}")
            fail += 1
            continue
        if not fname:
            print(f"SKIP {aid} no file")
            fail += 1
            continue
        url = resolve_file_url(fname)
        if not url:
            print(f"SKIP {aid} no url for {fname}")
            fail += 1
            time.sleep(DELAY_SEC)
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MedalBot/1.0 (medal3)"})
            raw = urllib.request.urlopen(req, timeout=90).read()
            im = process_image(raw)
            if im is None:
                print(f"FAIL {aid} blank/invalid image")
                fail += 1
                continue
            im.save(out, "PNG")
            print(f"OK {i+1}/{len(by_asset)} {aid}")
            ok += 1
        except Exception as e:
            print(f"FAIL {aid} {e}")
            fail += 1
        time.sleep(DELAY_SEC)

    print(f"Done ok={ok} fail={fail} total_assets={len(by_asset)}")


if __name__ == "__main__":
    main()
