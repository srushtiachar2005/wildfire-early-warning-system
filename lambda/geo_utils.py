"""
geo_utils.py
============
Haversine distance calculation and spatial helper utilities.
Pure Python — no external libraries required.
"""

import math
import logging

logger = logging.getLogger(__name__)

EARTH_RADIUS_KM = 6371.0  # Mean radius of Earth


def haversine_distance_km(lat1: float, lon1: float,
                           lat2: float, lon2: float) -> float:
    """
    Calculate great-circle distance between two points using the Haversine formula.

    Args:
        lat1, lon1: Coordinates of point A (decimal degrees)
        lat2, lon2: Coordinates of point B (decimal degrees)

    Returns:
        Distance in kilometres (rounded to 2 decimal places).

    Formula:
        a = sin^2(delta_lat/2) + cos(lat1) * cos(lat2) * sin^2(delta_lon/2)
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        d = R * c
    """
    lat1_r = math.radians(lat1)
    lon1_r = math.radians(lon1)
    lat2_r = math.radians(lat2)
    lon2_r = math.radians(lon2)

    d_lat = lat2_r - lat1_r
    d_lon = lon2_r - lon1_r

    a = (math.sin(d_lat / 2) ** 2
         + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(d_lon / 2) ** 2)

    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(EARTH_RADIUS_KM * c, 2)


def find_nearest_protected_location(hotspot_lat: float, hotspot_lon: float,
                                    protected_locations: list) :
    """
    Find the closest protected location to a hotspot.

    Args:
        hotspot_lat:         Hotspot latitude (decimal degrees)
        hotspot_lon:         Hotspot longitude (decimal degrees)
        protected_locations: List of {id, name, lat, lon} dicts

    Returns:
        Dict: {location_id, name, lat, lon, distance_km}
        None if the list is empty.
    """
    if not protected_locations:
        return None

    nearest      = None
    nearest_dist = float("inf")

    for loc in protected_locations:
        dist = haversine_distance_km(
            hotspot_lat, hotspot_lon,
            float(loc["lat"]), float(loc["lon"])
        )
        if dist < nearest_dist:
            nearest_dist = dist
            nearest = {
                "location_id": loc["id"],
                "name":        loc["name"],
                "lat":         float(loc["lat"]),
                "lon":         float(loc["lon"]),
                "distance_km": dist,
            }

    return nearest


def google_maps_link(lat: float, lon: float) -> str:
    """Return a clickable Google Maps URL for the given coordinates."""
    return f"https://www.google.com/maps?q={lat},{lon}"
