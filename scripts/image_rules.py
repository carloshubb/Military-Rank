"""Rules for accepting only isolated device images (not ribbons/composites)."""

from __future__ import annotations

import re

# Filename substrings that indicate ribbon/medal/composite — reject
REJECT_SUBSTRINGS = (
    "ribbon",
    "medal_ribbon",
    "medal ribbon",
    "_medal",
    "medal.svg",
    "medal.png",
    "medal.jpg",
    "puc",
    "pucription",
    "eic_",
    "_eic",
    "expeditionary_service",
    "expeditionary service",
    "adsm",
    "airliftdev",
    "katrina",
    "nautilus_navy",
    "pucribbon",
    "gold_frame.png",
    "with_gold_frame",
    "with gold frame",
    "marksmanship_ribbon",
    "marksmanship ribbon",
    "rifle_marksmanship_ribbon",
    "pistol_shot_ribbon",
    "distinguished_marksman_ribbon",
    "battle effectiveness award ribbon",
    "4th_award.svg",
    "agc_10",
    "armed_forces_reserve_medal_with",
    "coast_guard_unit_commendation",
)

# Entries with no acceptable Commons device-only asset (Wikipedia has no isolated file)
MANUAL_ONLY_DEVICES = frozenset(
    {
        "Campaign clasp",
        "Gold frame",
        "Globe Device",
        "Hurricane Device",
        '"N" Device (Navy)',
        "Enlistment Bar",
        "Wintered Over Device",
    }
)

# Variant-level manual (device exists but this variant's file is bad)
MANUAL_VARIANTS = {
    ("Marksmanship Device", "Sharpshooter"),
    ('"E" device', "Silver"),
}


def normalize_filename(name: str) -> str:
    return name.replace("_", " ").strip().lower()


def rejection_reason(filename: str | None, base_device: str, variant: str = "") -> str | None:
    """Return reason string if source must not be used; None if OK to try."""
    if base_device in MANUAL_ONLY_DEVICES:
        return "No isolated device image on Wikipedia — needs manual image"
    if (base_device, variant) in MANUAL_VARIANTS:
        return "Only ribbon/composite available — needs manual image"
    if not filename:
        return "No source file configured"
    low = normalize_filename(filename)
    low_us = filename.lower().replace(" ", "_")
    # Known device-only Commons naming patterns (filename contains "ribbon" but is the device)
    if low_us.startswith("ribbon_device_") or "ribbonstar-" in low_us:
        return None
    if low_us.endswith("_device.png") or low_us.endswith("_device.svg") or "_device." in low_us:
        return None
    if "award_numeral" in low_us or "oak_leaf" in low_us or "oakleaf" in low_us:
        return None
    for pat in REJECT_SUBSTRINGS:
        if pat in low or pat in low_us:
            return f"Rejected composite source: {filename}"
    # Berlin AirliftDev is a ribbon bar photo
    if "airliftdev" in low:
        return f"Rejected ribbon composite: {filename}"
    return None


def is_allowed_source(filename: str | None, base_device: str, variant: str = "") -> bool:
    return rejection_reason(filename, base_device, variant) is None
