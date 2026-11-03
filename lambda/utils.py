"""
utils.py
========
Utility functions: protected location config loading and validation.

Protected locations are supplied as a JSON array in the
PROTECTED_LOCATIONS environment variable.

Format:
  [
    {"id": "LOC001", "name": "Bandipur Tiger Reserve", "lat": 11.6693, "lon": 76.6327},
    {"id": "LOC002", "name": "Yosemite National Park",  "lat": 37.8651, "lon": -119.5383}
  ]

Production recommendation:
  Store this JSON in AWS Systems Manager Parameter Store (SecureString)
  and fetch it here via boto3 SSM client instead of relying on env vars.
"""

import json
import logging
import os

logger = logging.getLogger(__name__)

ENV_VAR_NAME = "PROTECTED_LOCATIONS"

# Built-in defaults used only when PROTECTED_LOCATIONS env var is not set.
# Replace or augment with your real protected zones.
DEFAULT_LOCATIONS = [
    {"id": "LOC001", "name": "Bandipur Tiger Reserve, India",          "lat": 11.6693,  "lon":  76.6327},
    {"id": "LOC002", "name": "Nagarhole National Park, India",         "lat": 12.0530,  "lon":  76.1200},
    {"id": "LOC003", "name": "Mudumalai Wildlife Sanctuary, India",    "lat": 11.5860,  "lon":  76.6430},
    {"id": "LOC004", "name": "Yosemite National Park, USA",            "lat": 37.8651,  "lon": -119.5383},
    {"id": "LOC005", "name": "Amazon Rainforest (Manaus), Brazil",     "lat": -3.1190,  "lon":  -60.0217},
    {"id": "LOC006", "name": "Black Forest, Germany",                  "lat": 48.3705,  "lon":    8.1000},
    {"id": "LOC007", "name": "Blue Mountains, Australia",              "lat": -33.7022, "lon":  150.3103},
]


def get_protected_locations() -> list:
    """
    Load and validate protected location definitions.

    Returns:
        List of dicts: [{id, name, lat, lon}, ...]

    Falls back to DEFAULT_LOCATIONS when env var is absent (for local testing).
    """
    raw = os.environ.get(ENV_VAR_NAME, "").strip()
    if not raw:
        logger.warning(
            f"Env var {ENV_VAR_NAME} not set. "
            "Using built-in default locations (not suitable for production)."
        )
        return DEFAULT_LOCATIONS

    try:
        locations = json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.error(f"Failed to parse {ENV_VAR_NAME} as JSON: {exc}. Using defaults.")
        return DEFAULT_LOCATIONS

    if not isinstance(locations, list) or not locations:
        logger.error(f"{ENV_VAR_NAME} must be a non-empty JSON array. Using defaults.")
        return DEFAULT_LOCATIONS

    validated = []
    for i, loc in enumerate(locations):
        missing = [k for k in ("id", "name", "lat", "lon") if k not in loc]
        if missing:
            logger.warning(f"Location index {i} missing fields {missing} — skipped.")
            continue
        validated.append(loc)

    if not validated:
        logger.error("No valid protected locations after validation. Using defaults.")
        return DEFAULT_LOCATIONS

    logger.info(f"Loaded {len(validated)} protected locations from env config.")
    return validated
