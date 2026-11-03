"""
test_geo_utils.py
Unit tests for Haversine distance and spatial utilities.
Run: pytest tests/ -v
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))

import pytest
from geo_utils import haversine_distance_km, find_nearest_protected_location, google_maps_link


class TestHaversineDistance:
    def test_same_point_zero(self):
        assert haversine_distance_km(0, 0, 0, 0) == 0.0

    def test_london_paris_approx_343km(self):
        d = haversine_distance_km(51.5074, -0.1278, 48.8566, 2.3522)
        assert 340 <= d <= 346, f"Expected ~343 km, got {d}"

    def test_one_degree_lat_approx_111km(self):
        d = haversine_distance_km(0, 0, 1, 0)
        assert 110 <= d <= 112

    def test_returns_float(self):
        assert isinstance(haversine_distance_km(10, 20, 10.5, 20.5), float)

    def test_symmetry(self):
        d1 = haversine_distance_km(10, 20, 30, 40)
        d2 = haversine_distance_km(30, 40, 10, 20)
        assert abs(d1 - d2) < 0.01


class TestFindNearest:
    LOCS = [
        {"id": "A", "name": "Alpha", "lat": 10.0, "lon": 10.0},
        {"id": "B", "name": "Beta",  "lat": 20.0, "lon": 20.0},
    ]

    def test_returns_none_for_empty(self):
        assert find_nearest_protected_location(0, 0, []) is None

    def test_finds_correct_nearest(self):
        result = find_nearest_protected_location(10.1, 10.1, self.LOCS)
        assert result["location_id"] == "A"

    def test_distance_is_zero_at_exact_location(self):
        result = find_nearest_protected_location(10.0, 10.0, self.LOCS)
        assert result["distance_km"] == 0.0

    def test_result_has_required_keys(self):
        result = find_nearest_protected_location(10.0, 10.0, self.LOCS)
        for key in ("location_id", "name", "lat", "lon", "distance_km"):
            assert key in result


class TestGoogleMapsLink:
    def test_contains_coordinates(self):
        link = google_maps_link(12.34, 56.78)
        assert "12.34" in link and "56.78" in link

    def test_is_valid_url(self):
        assert google_maps_link(0, 0).startswith("https://www.google.com/maps")
