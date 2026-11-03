"""
hotspot_processor.py
====================
Parses NASA FIRMS CSV data and filters hotspots within a configured
radius of protected locations using the Haversine formula.

Supports both VIIRS (low/nominal/high) and MODIS (0-100 integer) schemas.
"""

import csv
import io
import logging
import hashlib
from datetime import datetime, timezone

from geo_utils import (haversine_distance_km,
                       find_nearest_protected_location,
                       google_maps_link)

logger = logging.getLogger(__name__)

# Confidence level ordering for threshold comparison
CONFIDENCE_ORDER = {"low": 0, "nominal": 1, "high": 2}


def _normalize_confidence(raw: str, source: str) -> str:
    """
    Normalize confidence to standard low / nominal / high string.

    VIIRS: already "low" | "nominal" | "high" (or single-char l/n/h)
    MODIS: integer 0-100  ->  0-39=low, 40-79=nominal, 80-100=high
    """
    val = raw.strip().lower()

    # Single-char VIIRS abbreviations
    single = {"l": "low", "n": "nominal", "h": "high"}
    if val in single:
        return single[val]
    if val in CONFIDENCE_ORDER:
        return val

    # MODIS integer band
    try:
        n = int(val)
        if n >= 80:   return "high"
        if n >= 40:   return "nominal"
        return "low"
    except ValueError:
        logger.warning(f"Unknown confidence value {raw!r} — defaulting to nominal.")
        return "nominal"


def _generate_hotspot_id(lat: str, lon: str,
                          acq_date: str, acq_time: str) -> str:
    """
    Deterministic hotspot ID via SHA-256 of key positional/temporal fields.
    Truncated to 16 hex chars — sufficient for deduplication key.
    """
    raw = f"{lat}|{lon}|{acq_date}|{acq_time}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def parse_csv(csv_content: str, source: str) -> list:
    """
    Parse a raw FIRMS CSV string into a list of normalised hotspot dicts.

    Returns:
        List of dicts with keys:
          hotspot_id, latitude, longitude, timestamp, confidence,
          frp, brightness, source, maps_link
    """
    hotspots = []
    reader   = csv.DictReader(io.StringIO(csv_content))

    for row_num, row in enumerate(reader, start=2):
        try:
            lat      = float(row["latitude"])
            lon      = float(row["longitude"])
            acq_date = row["acq_date"].strip()
            acq_time = row.get("acq_time", "0000").strip().zfill(4)
            conf     = _normalize_confidence(row.get("confidence", "nominal"), source)
            frp      = float(row.get("frp", 0) or 0)
            # bright_ti4 = VIIRS; brightness = MODIS
            brightness = float(
                row.get("bright_ti4", row.get("brightness", 0)) or 0
            )

            hour   = int(acq_time[:2])
            minute = int(acq_time[2:])
            ts     = f"{acq_date}T{hour:02d}:{minute:02d}:00Z"

            hotspots.append({
                "hotspot_id": _generate_hotspot_id(
                    row["latitude"], row["longitude"], acq_date, acq_time
                ),
                "latitude":   lat,
                "longitude":  lon,
                "timestamp":  ts,
                "confidence": conf,
                "frp":        frp,
                "brightness": brightness,
                "source":     source,
                "maps_link":  google_maps_link(lat, lon),
            })

        except (KeyError, ValueError) as exc:
            logger.warning(f"Skipping malformed CSV row {row_num}: {exc}")
            continue

    logger.info(f"Parsed {len(hotspots)} valid hotspots from CSV.")
    return hotspots


def _meets_confidence_threshold(hotspot_conf: str, threshold: str) -> bool:
    """Return True when hotspot confidence >= configured threshold."""
    return (CONFIDENCE_ORDER.get(hotspot_conf, 0)
            >= CONFIDENCE_ORDER.get(threshold, 0))


def parse_and_filter_hotspots(csv_content: str,
                               protected_locations: list,
                               radius_km: float,
                               confidence_threshold: str) -> list:
    """
    Parse FIRMS CSV and return only hotspots that:
      1. Meet or exceed the confidence threshold
      2. Fall within radius_km of at least one protected location

    Returns list of enriched hotspot dicts with nearest_location data.
    """
    # Infer source from env or default
    import os
    source = os.environ.get("FIRMS_SOURCE", "VIIRS_SNPP_NRT")

    all_hotspots        = parse_csv(csv_content, source)
    nearby              = []
    skipped_confidence  = 0
    skipped_distance    = 0

    for hs in all_hotspots:
        # Filter 1: Confidence threshold
        if not _meets_confidence_threshold(hs["confidence"], confidence_threshold):
            skipped_confidence += 1
            continue

        # Filter 2: Proximity to any protected location (Haversine)
        nearest = find_nearest_protected_location(
            hs["latitude"], hs["longitude"], protected_locations
        )
        if nearest is None or nearest["distance_km"] > radius_km:
            skipped_distance += 1
            continue

        # Enrich hotspot with location context
        hs["nearest_location"] = nearest
        hs["location_id"]      = nearest["location_id"]
        nearby.append(hs)

    logger.info(
        f"Filter results: {len(nearby)} nearby | "
        f"{skipped_confidence} below confidence | "
        f"{skipped_distance} out of {radius_km} km radius."
    )
    return nearby
