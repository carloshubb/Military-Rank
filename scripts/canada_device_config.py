"""Canadian Forces ribbon devices (DND medals chart — very few types)."""

COUNTRY = "Canada"
SERVICE = "Canadian Armed Forces"
BASE_CHART = (
    "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index.html"
)
CA_MEDIA = "https://www.canada.ca/content/dam/themes/defence/caf/dhr/medals/"

# One row per device variant; worn on undress ribbons unless noted.
DEVICE_ENTRIES = [
    {
        "name": "Maple Leaf device",
        "variant": "Silver",
        "size": "",
        "source_url": CA_MEDIA + "maple-leaves-2-300.png",
        "page": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/maple-leaves.html",
        "commons_file": None,
        "crop": "silver",  # split from composite if needed
    },
    {
        "name": "Maple Leaf device",
        "variant": "Gold",
        "size": "",
        "source_url": CA_MEDIA + "maple-leaves-3-300.png",
        "page": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/maple-leaves.html",
        "commons_file": None,
        "crop": "gold",
    },
    {
        "name": "Maple Leaf device",
        "variant": "Red",
        "size": "",
        "source_url": CA_MEDIA + "maple-leaves-300.png",
        "page": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/maple-leaves.html",
        "commons_file": None,
        "crop": "red",
    },
    {
        "name": "Mention in Dispatches insignia",
        "variant": "",
        "size": "30 mm × 9 mm",
        "source_url": CA_MEDIA + "05-02-mention-dispatches-tn-200x200.png",
        "page": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/mention-dispatches.html",
        "commons_file": None,
        "crop": None,
    },
    {
        "name": "Shield device",
        "variant": "Silver (SWASM Afghanistan bar)",
        "size": "",
        "source_url": CA_MEDIA + "shield-device-300.png",
        "page": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/shield.html",
        "commons_file": None,
        "crop": None,
    },
    {
        "name": "Canadian Forces' Decoration rosette",
        "variant": "",
        "size": "",
        "source_url": None,
        "page": "https://www.canada.ca/en/department-national-defence/services/medals/medals-chart-index/canadian-forces-decoration-cd.html",
        "commons_file": "CdnForcesDecoration+1rosette.PNG",
        "crop": None,
    },
]
