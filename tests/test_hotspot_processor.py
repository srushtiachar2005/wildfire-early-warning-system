"""
test_hotspot_processor.py
Unit tests for CSV parsing and spatial filtering.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
os.environ.setdefault("FIRMS_SOURCE", "VIIRS_SNPP_NRT")

import pytest
from hotspot_processor import (
    parse_csv, parse_and_filter_hotspots,
    _normalize_confidence, _generate_hotspot_id,
)

# Minimal valid VIIRS CSV
VIIRS_CSV = """latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_ti5,frp,daynight
11.67,76.63,350.2,0.39,0.36,2024-03-15,0430,N,VIIRS,nominal,2.0NRT,290.1,15.3,N
40.00,100.00,330.0,0.40,0.37,2024-03-15,0431,N,VIIRS,high,2.0NRT,285.0,8.1,N
11.65,76.61,310.0,0.38,0.35,2024-03-15,0432,N,VIIRS,low,2.0NRT,280.5,3.2,N
"""

LOCS = [{"id": "LOC001", "name": "Bandipur", "lat": 11.67, "lon": 76.63}]


class TestNormalizeConfidence:
    def test_nominal_string(self):  assert _normalize_confidence("nominal", "VIIRS_SNPP_NRT") == "nominal"
    def test_single_char_h(self):   assert _normalize_confidence("h", "VIIRS_SNPP_NRT") == "high"
    def test_single_char_l(self):   assert _normalize_confidence("l", "VIIRS_SNPP_NRT") == "low"
    def test_modis_90(self):        assert _normalize_confidence("90", "MODIS_NRT") == "high"
    def test_modis_55(self):        assert _normalize_confidence("55", "MODIS_NRT") == "nominal"
    def test_modis_20(self):        assert _normalize_confidence("20", "MODIS_NRT") == "low"
    def test_unknown_defaults(self):assert _normalize_confidence("??", "VIIRS") == "nominal"


class TestParseCSV:
    def test_row_count(self):
        hs = parse_csv(VIIRS_CSV, "VIIRS_SNPP_NRT")
        assert len(hs) == 3

    def test_coordinates(self):
        hs = parse_csv(VIIRS_CSV, "VIIRS_SNPP_NRT")
        assert hs[0]["latitude"]  == 11.67
        assert hs[0]["longitude"] == 76.63

    def test_deterministic_id(self):
        hs1 = parse_csv(VIIRS_CSV, "VIIRS_SNPP_NRT")
        hs2 = parse_csv(VIIRS_CSV, "VIIRS_SNPP_NRT")
        assert hs1[0]["hotspot_id"] == hs2[0]["hotspot_id"]

    def test_confidence_values(self):
        hs = parse_csv(VIIRS_CSV, "VIIRS_SNPP_NRT")
        assert hs[0]["confidence"] == "nominal"
        assert hs[1]["confidence"] == "high"
        assert hs[2]["confidence"] == "low"

    def test_timestamp_contains_date(self):
        hs = parse_csv(VIIRS_CSV, "VIIRS_SNPP_NRT")
        assert "2024-03-15" in hs[0]["timestamp"]

    def test_empty_csv_returns_empty(self):
        header = VIIRS_CSV.splitlines()[0] + "\n"
        assert parse_csv(header, "VIIRS_SNPP_NRT") == []

    def test_malformed_row_skipped(self):
        bad = VIIRS_CSV + "NOTNUM,NOTNUM,bad,bad,bad,bad,bad,N,VIIRS,high,2.0NRT,0,0,N\n"
        assert len(parse_csv(bad, "VIIRS_SNPP_NRT")) == 3

    def test_has_maps_link(self):
        hs = parse_csv(VIIRS_CSV, "VIIRS_SNPP_NRT")
        assert "google.com/maps" in hs[0]["maps_link"]


class TestFilterHotspots:
    def test_nearby_included(self):
        result = parse_and_filter_hotspots(VIIRS_CSV, LOCS, 50, "low")
        assert len(result) >= 1

    def test_tight_radius_excludes_distant(self):
        result = parse_and_filter_hotspots(VIIRS_CSV, LOCS, 5, "low")
        for hs in result:
            assert hs["nearest_location"]["distance_km"] <= 5

    def test_high_confidence_filter(self):
        result = parse_and_filter_hotspots(VIIRS_CSV, LOCS, 50, "high")
        for hs in result:
            assert hs["confidence"] == "high"

    def test_enriched_with_location_data(self):
        result = parse_and_filter_hotspots(VIIRS_CSV, LOCS, 50, "low")
        for hs in result:
            assert "nearest_location" in hs
            assert "location_id" in hs
