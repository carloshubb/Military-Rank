"""UK Armed Forces ribbon devices — all services use the same devices (per Wikipedia)."""

COUNTRY = "United Kingdom"
SERVICE = "British Armed Forces"
WIKI_BASE = "https://en.wikipedia.org/wiki/"
SOURCE_PAGE = WIKI_BASE + "Awards_and_decorations_of_the_British_Armed_Forces"

# Curated from Wikipedia «Devices» section (page bottom) + Level 4 commendation insignia.
DEVICE_ENTRIES = [
    # --- Devices (bottom of Awards and decorations page) ---
    {
        "category": "Devices",
        "name": "Rosette",
        "variant": "",
        "size": "~9 mm",
        "wiki": "Rosette (decoration)",
        "commons_file": "Rosette_Silver_200px.png",
        "notes": "Worn on ribbon bar for award of a bar or specified operational zone.",
    },
    {
        "category": "Devices",
        "name": "Crossed silver oak leaves",
        "variant": "Gallantry on OBE/BEM",
        "size": "",
        "wiki": "Order of the British Empire",
        "commons_file": "Crossed_silver_oakleaves.PNG",
        "notes": "Emblem for gallantry awards of the OBE and BEM from 1958.",
    },
    {
        "category": "Devices",
        "name": "Medal bar",
        "variant": "Decoration bar",
        "size": "",
        "wiki": "Medal bar",
        "commons_file": "UK MM w Bar ribbon.svg",
        "notes": "Worn on full-size decoration riband for each additional award.",
    },
    {
        "category": "Devices",
        "name": "Medal clasp",
        "variant": "Campaign clasp",
        "size": "",
        "wiki": "Medal bar",
        "commons_file": "General_Service_Medal_1962_BAR.svg",
        "notes": "Campaign/battle clasp on campaign medal riband; also worn miniature on ribbon bar.",
    },
    # --- Mention in Dispatches ---
    {
        "category": "Commendation devices",
        "name": "Mention in Dispatches",
        "variant": "Bronze spray (1914-1920)",
        "size": "",
        "wiki": "Mentioned in dispatches",
        "commons_file": "Ribbon - Victory Medal MID.png",
    },
    {
        "category": "Commendation devices",
        "name": "Mention in Dispatches",
        "variant": "Bronze oak leaf (1920-1993)",
        "size": "",
        "wiki": "Mentioned in dispatches",
        "commons_file": "UK MID 1920-94.svg",
    },
    {
        "category": "Commendation devices",
        "name": "Mention in Dispatches",
        "variant": "Silver oak leaf (1994+)",
        "size": "",
        "wiki": "Mentioned in dispatches",
        "commons_file": "UK MID 1994.svg",
    },
    # --- King's / Queen's Commendations (ribbon emblems) ---
    {
        "category": "Commendation devices",
        "name": "King's Commendation for Brave Conduct",
        "variant": "Silver laurel (1939-1994 as Queen's)",
        "size": "",
        "wiki": "King's Commendation for Brave Conduct",
        "commons_file": "SilverLaurelLeaf ribbon.png",
    },
    {
        "category": "Commendation devices",
        "name": "King's Commendation for Valuable Service in the Air",
        "variant": "",
        "size": "",
        "wiki": "King's Commendation for Valuable Service in the Air",
        "commons_file": "General Service Medal with QCVS device.svg",
    },
    {
        "category": "Commendation devices",
        "name": "King's Commendation for Bravery",
        "variant": "",
        "size": "",
        "wiki": "King's Commendation for Bravery",
        "commons_file": "Queen's Commendation for Bravery.png",
    },
    {
        "category": "Commendation devices",
        "name": "King's Commendation for Bravery in the Air",
        "variant": "",
        "size": "",
        "wiki": "King's Commendation for Bravery in the Air",
        "commons_file": "King's Commendation for Brave Conduct badge.jpg",
    },
    {
        "category": "Commendation devices",
        "name": "King's Commendation for Valuable Service",
        "variant": "",
        "size": "",
        "wiki": "King's Commendation for Valuable Service",
        "commons_file": "Queen's Commendation for Valuable Service.png",
    },
    # --- Tour / multiple-tour indicators (UN, NATO, MFO) ---
    {
        "category": "Tour numerals",
        "name": "Tour numeral",
        "variant": "UN (silver Arabic)",
        "size": "",
        "wiki": "United Nations Medal",
        "commons_file": "Award numeral 2.svg",
    },
    {
        "category": "Tour numerals",
        "name": "Tour numeral",
        "variant": "NATO (bronze Arabic, first type)",
        "size": "",
        "wiki": "NATO Medal",
        "commons_file": "Award numeral 3.svg",
    },
    {
        "category": "Tour numerals",
        "name": "Tour numeral",
        "variant": "NATO (second type, on clasp plate)",
        "size": "",
        "wiki": "NATO Medal",
        "commons_file": "Award numeral 4.svg",
    },
    # --- Representative campaign / star clasps (worn on ribbon bar) ---
    {
        "category": "Campaign star clasps",
        "name": "1939-45 Star clasp",
        "variant": "Battle of Britain",
        "size": "",
        "wiki": "1939-45 Star",
        "commons_file": "39-45_Star_BAR.svg",
    },
    {
        "category": "Campaign star clasps",
        "name": "Atlantic Star clasp",
        "variant": "France and Germany",
        "size": "",
        "wiki": "Atlantic Star",
        "commons_file": "Clasp_-_Atlantic_&_France_and_Germany.png",
    },
    {
        "category": "Campaign star clasps",
        "name": "Atlantic Star clasp",
        "variant": "Air Crew Europe",
        "size": "",
        "wiki": "Atlantic Star",
        "commons_file": "Clasp_-_Atlantic_&_Air_Crew_Europe.png",
    },
]
