"""Split Good Conduct clasp grid (Bronze | Silver | Gold × 1-5 loops) into device PNGs."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "MedalBot/1.0 (medal3; good conduct clasp split)"
# Wikimedia Commons (Joseph Kiselewski / US Army Institute of Heraldry), curid=4615909
COMMONS_REF = ROOT / "images" / "reference" / "Subsequent-Award-Loop-Clasp.png"
COMMONS_URL = (
    "https://upload.wikimedia.org/wikipedia/commons/3/32/Subsequent-Award-Loop-Clasp.png"
)
# User grid screenshot (same 3×5 layout)
REF_GRID = Path(
    r"C:\Users\b\.cursor\projects\e-1freelancer-medal3\assets\c__Users_b_AppData_Roaming_Cursor_User_workspaceStorage_6895c13bf82e26e9493ff7a6281bbcec_images_image-ba5a7cf1-2b27-444e-969e-11e7bf8d4d63.png"
)
OUT_DIR = ROOT / "images" / "good_conduct_clasps"

METALS = ["Bronze", "Silver", "Gold"]
WORD = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five"}

# (metal_col_index, loop_row_index 1-5) — Bronze has no 1-loop clasp
VARIANTS = [
    ("Bronze", 2),
    ("Bronze", 3),
    ("Bronze", 4),
    ("Bronze", 5),
    ("Silver", 1),
    ("Silver", 2),
    ("Silver", 3),
    ("Silver", 4),
    ("Silver", 5),
    ("Gold", 1),
    ("Gold", 2),
    ("Gold", 3),
    ("Gold", 4),
    ("Gold", 5),
]


def slug(metal: str, loops: int) -> str:
    return f"{metal.lower()}_good_conduct_clasp_{loops}_loop{'s' if loops != 1 else ''}"


def fetch_commons_ref() -> Path | None:
    if COMMONS_REF.exists():
        return COMMONS_REF
    COMMONS_REF.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(COMMONS_URL, headers={"User-Agent": USER_AGENT})
    try:
        raw = urllib.request.urlopen(req, timeout=90).read()
        COMMONS_REF.write_bytes(raw)
        return COMMONS_REF
    except Exception as exc:
        print("Commons download skipped:", exc)
        return None


def load_ref() -> Image.Image:
    fetch_commons_ref()
    for p in (COMMONS_REF, REF_GRID):
        if p.exists():
            print("Reference:", p)
            return Image.open(p).convert("RGBA")
    raise SystemExit("No reference image found")


def alpha_mask(im: Image.Image) -> np.ndarray:
    a = np.array(im.split()[-1], dtype=np.uint8)
    rgb = np.array(im.convert("RGB"))
    dark = (rgb.sum(axis=2) < 720) & (a > 40)
    return dark


def equal_grid(w: int, h: int) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Fixed 3 columns × 5 rows (matches heraldry sheet layout)."""
    cols = [(i * w // 3, (i + 1) * w // 3) for i in range(3)]
    rows = [(i * h // 5, (i + 1) * h // 5) for i in range(5)]
    return cols, rows


def tight_crop(im: Image.Image) -> Image.Image | None:
    im = im.convert("RGBA")
    bbox = im.getbbox()
    if not bbox:
        return None
    return im.crop(bbox)


def cell_ink(im: Image.Image, box: tuple[int, int, int, int]) -> int:
    return int(alpha_mask(im.crop(box)).sum())


def split_grid(im: Image.Image) -> dict[tuple[str, int], Image.Image]:
    w, h = im.size
    col_bands, row_bands = equal_grid(w, h)
    # Bronze row 1 is empty; other cells have ~2.5× more ink
    bx0, bx1 = col_bands[0]
    ry0, ry1 = row_bands[0]
    bronze_row1_ink = cell_ink(im, (bx0, ry0, bx1, ry1))
    ink_floor = max(12000, bronze_row1_ink * 2)

    out: dict[tuple[str, int], Image.Image] = {}
    for col_i, metal in enumerate(METALS):
        x0, x1 = col_bands[col_i]
        for row_i in range(5):
            loops = row_i + 1
            y0, y1 = row_bands[row_i]
            pad = 4
            box = (x0 + pad, y0 + pad, x1 - pad, y1 - pad)
            if metal == "Bronze" and loops == 1:
                continue
            if cell_ink(im, box) < ink_floor:
                continue
            crop = tight_crop(im.crop(box))
            if crop and crop.width > 20 and crop.height > 8:
                out[(metal, loops)] = crop
    return out


def main():
    im = load_ref()
    cells = split_grid(im)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    for metal, loops in VARIANTS:
        key = (metal, loops)
        crop = cells.get(key)
        if crop is None:
            print("MISSING", metal, loops)
            continue
        name = slug(metal, loops)
        out = OUT_DIR / f"{name}.png"
        crop.save(out, "PNG")
        display = f"{metal} Good Conduct Clasp with {WORD[loops]} Loop{'s' if loops != 1 else ''}"
        manifest.append({"metal": metal, "loops": loops, "file": out.name, "display": display})
        print(display, crop.size)
    (ROOT / "data" / "good_conduct_clasps.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Saved {len(manifest)}/14 to {OUT_DIR}")


if __name__ == "__main__":
    main()
