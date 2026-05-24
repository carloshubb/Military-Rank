import json
import re
from pathlib import Path

def slug(s):
    s = re.sub(r"[^\w\s-]", "", s.lower())
    return re.sub(r"[-\s]+", "_", s).strip("_")[:80]

imgs = {p.stem for p in Path(r"e:\1freelancer\medal3\images\us_devices").glob("*.png")}
rows = json.loads(Path(r"e:\1freelancer\medal3\data\devices_rows.json").read_text(encoding="utf-8"))
covered = sum(1 for r in rows if slug(f"{r['base']}_{r['variant']}_{r['size']}") in imgs)
print("png", len(imgs), "rows", len(rows), "covered", covered)
missing_assets = sorted({slug(f"{r['base']}_{r['variant']}_{r['size']}") for r in rows} - imgs)
print("missing assets", len(missing_assets))
for a in missing_assets[:20]:
    print(" ", a)
