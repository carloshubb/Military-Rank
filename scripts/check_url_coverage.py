import json
from pathlib import Path
from device_config import DEVICE_ENTRIES

urls = json.loads(Path(r"e:\1freelancer\medal3\data\commons_urls.json").read_text(encoding="utf-8"))
need = set()
for e in DEVICE_ENTRIES:
    need.update((e.get("files") or {}).values())

for f in sorted(need):
    hit = None
    for k in urls:
        if k.replace(" ", "_").lower() == f.replace(" ", "_").lower() or f.lower() in k.lower():
            hit = k
            break
    print(("OK" if hit else "MISS"), f, "->", hit or "")
