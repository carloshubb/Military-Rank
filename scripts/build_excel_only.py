"""Rebuild Excel from existing verified PNGs (no downloads)."""
from build_us_devices import (
    DATA_DIR,
    OUT_XLSX,
    expand_rows,
    rejection_reason,
    slug,
    write_excel,
)
from pathlib import Path

IMG_DIR = Path(__file__).resolve().parent.parent / "images" / "us_devices"


def main():
    rows = expand_rows()
    paths = []
    statuses = []
    for row in rows:
        aid = slug(f"{row['base']}_{row['variant']}_{row['size']}")
        p = IMG_DIR / f"{aid}.png"
        reason = rejection_reason(row.get("file"), row["base"], row.get("variant", ""))
        if reason:
            paths.append(None)
            statuses.append(reason)
        elif p.exists():
            paths.append(p)
            statuses.append("OK")
        else:
            paths.append(None)
            statuses.append("Pending — run build_us_devices.py")

    got = sum(1 for s in statuses if s == "OK")
    print(f"Rows {len(rows)}, embedded images {got}")
    write_excel(rows, paths, statuses)
    (DATA_DIR / "missing_images.txt").write_text(
        "\n".join(
            f"{r['device']} / {r['service']} — {s}"
            for r, s in zip(rows, statuses)
            if s != "OK"
        ),
        encoding="utf-8",
    )
    print(f"Saved {OUT_XLSX}")


if __name__ == "__main__":
    main()
