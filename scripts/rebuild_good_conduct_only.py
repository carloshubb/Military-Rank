"""Copy Good Conduct clasp PNGs and rebuild US quality Excel (fast path)."""
from __future__ import annotations

import json
from pathlib import Path

from build_quality import (
    DATA_DIR,
    IMG_DIR,
    build_manifest,
    download_asset,
    expand_rows,
    slug,
    write_excel,
)

ROOT = Path(__file__).resolve().parent.parent


def main():
    manifest_path = DATA_DIR / "quality_manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        print(f"Using cached manifest ({len(manifest)} entries)")
    else:
        manifest = build_manifest()
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    rows = expand_rows(manifest)
    asset_cache = {}
    for m in manifest:
        aid = slug(f"{m['base']}_{m['variant']}_{m['size']}")
        if aid not in asset_cache:
            asset_cache[aid] = download_asset(
                m.get("file"),
                m["base"],
                m.get("variant", ""),
                aid,
                m.get("local_subdir"),
            )
    paths, statuses = [], []
    for row in rows:
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        p, st = asset_cache.get(aid, (None, "Pending"))
        paths.append(p if st == "OK" else None)
        statuses.append(st)
    ok = sum(1 for s in statuses if s == "OK")
    gc_ok = sum(
        1
        for r, s in zip(rows, statuses)
        if s == "OK" and "Good Conduct Clasp" in r["device"]
    )
    print(f"OK: {ok}/{len(rows)} (Good Conduct: {gc_ok}/14)")
    saved = write_excel(rows, paths, statuses)
    print(f"Saved {saved}")


if __name__ == "__main__":
    main()
