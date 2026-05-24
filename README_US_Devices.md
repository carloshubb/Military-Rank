# Award Devices Catalogs (US, Canada & UK)

## United Kingdom

**Deliverable:** `UK_Award_Devices.xlsx` — `images/uk_devices/`

**18 rows** — one service column (**British Armed Forces**; RN, Army, and RAF share the same devices per the client). Sourced from the [Devices section at the bottom](https://en.wikipedia.org/wiki/Awards_and_decorations_of_the_British_Armed_Forces#Devices) of Wikipedia’s *Awards and decorations of the British Armed Forces*, plus commendation ribbon emblems and representative clasps/numerals.

| Category | Examples |
|----------|----------|
| Devices | Rosette, crossed silver oak leaves, medal bar, medal clasp |
| Commendation devices | Mention in Dispatches (3 variants), King’s Commendations |
| Tour numerals | UN / NATO types |
| Campaign star clasps | 1939–45 Star, Atlantic Star clasps |

```powershell
cd e:\1freelancer\medal3\scripts
python build_uk_devices.py
```

---

## Canada

**Deliverable:** `CA_Award_Devices.xlsx` — `images/ca_devices/`

**30 rows** from the chart sections **Insignia**, **Departmental Awards**, and **Memorials** on the [Canadian Medals Chart](https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index.html). Each row links to its official DND detail page (same pages you get when clicking a thumbnail on the chart).

| Section | Count | Examples |
|---------|------:|----------|
| Insignia | 10 | Mention in Dispatches, maple leaves (silver/gold/red), shield, tour numerals (4 types), rosette |
| Departmental Awards | 15 | CDS / GG / RCMP / Coast Guard commendations, St. John bars, CF unit commendation, etc. |
| Memorials | 5 | Memorial cross, ribbon, scroll, bar, Sacrifice Medal (chart thumbnail) |

```powershell
cd e:\1freelancer\medal3\scripts
python build_ca_manifest.py   # scrape all device pages → data/ca_devices_manifest.json
python build_canada_devices.py
```

You do **not** need to send individual links unless a specific row’s image looks wrong — the build uses the same URLs as the chart index.

---

## US

**Client sample (10 devices):** `US_Award_Devices_Sample_10.xlsx` — `images/sample_10/`

**Quality build (send this):** `US_Award_Devices_Quality_v3.xlsx` — `images/us_devices_quality/`  
Same layout as ranks sheet + **Image_Status** + **Wikipedia** link column. Only verified device-only PNGs embedded.

Legacy drafts: `US_Award_Devices.xlsx` (do not send — incomplete images).

| Country | Service | Device | Size | Description | Image_Status | Wikipedia | Image |
|---------|---------|--------|------|-------------|--------------|-----------|-------|

- **280 rows** from [Wikipedia: US military award devices](https://en.wikipedia.org/wiki/United_States_military_award_devices)
- **268 rows with OK images** (~92%) as of latest quality pass (includes **14 Army Good Conduct Clasp** variants)
- **26 rows** marked `No isolated device image on Wikipedia — needs manual image` (no wrong/ribbon/white placeholders)

## Image rules

Accepted: standalone files like `Ribbon Device C Bronze.png`, `Bronze_oak_leaf-3d.svg` (rasterized from Commons thumb), `Award numeral 3.svg`.

Rejected: filenames containing `ribbon`, `medal`, `PUC`, `ADSM`, marksmanship ribbon SVGs, etc.

Manual bucket (~24 rows): Campaign clasp, Gold frame, Globe Device, Hurricane Device, `"N" Device (Navy)`, Enlistment Bar, Wintered Over Device (bronze/gold), Marksmanship Sharpshooter, `"E" device` (Silver).

**Good Conduct Clasps (Army only):** Bronze/Silver/Gold with 1–5 loops — device names like `Silver Good Conduct Clasp with Two Loops`; images from client reference sheet (`scripts/split_good_conduct_clasps.py`).

See `data/quality_missing.txt` for the current missing list.

## Rebuild quality catalog

```powershell
cd e:\1freelancer\medal3\scripts
python fix_svg_cache.py          # optional: fix raw .svg URLs in commons_urls.json
python continue_quality_build.py # manifest + download + US_Award_Devices_Quality_v3.xlsx
```

Pilot sample only:

```powershell
python sample_10_devices.py
```
