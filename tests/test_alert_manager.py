"""
test_alert_manager.py
Unit tests for DynamoDB deduplication and SNS message formatting.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))

import pytest
from unittest.mock import MagicMock
from alert_manager import _is_already_notified, _build_sns_message


SAMPLE_HOTSPOT = {
    "hotspot_id":  "abc12345abcd5678",
    "location_id": "LOC001",
    "latitude":    11.67,
    "longitude":   76.63,
    "timestamp":   "2024-03-15T04:30:00Z",
    "confidence":  "high",
    "frp":         15.3,
    "source":      "VIIRS_SNPP_NRT",
    "maps_link":   "https://www.google.com/maps?q=11.67,76.63",
    "nearest_location": {
        "location_id": "LOC001",
        "name":        "Bandipur Tiger Reserve",
        "lat":         11.67,
        "lon":         76.63,
        "distance_km": 2.5,
    },
}


class TestDeduplication:
    def test_false_when_item_missing(self):
        tbl = MagicMock()
        tbl.get_item.return_value = {}
        assert _is_already_notified(tbl, "LOC001", "abc") is False

    def test_false_when_item_none(self):
        tbl = MagicMock()
        tbl.get_item.return_value = {"Item": None}
        assert _is_already_notified(tbl, "LOC001", "abc") is False

    def test_true_when_notified_flag_true(self):
        tbl = MagicMock()
        tbl.get_item.return_value = {"Item": {"notified_flag": True}}
        assert _is_already_notified(tbl, "LOC001", "abc") is True

    def test_false_on_dynamodb_error(self):
        from botocore.exceptions import ClientError
        tbl = MagicMock()
        tbl.get_item.side_effect = ClientError(
            {"Error": {"Code": "ResourceNotFoundException", "Message": "x"}}, "GetItem"
        )
        # Should default False — safer to re-alert than to miss one
        assert _is_already_notified(tbl, "LOC001", "abc") is False


class TestSNSMessage:
    def test_contains_location_name(self):
        msg = _build_sns_message(SAMPLE_HOTSPOT)
        assert "Bandipur Tiger Reserve" in msg

    def test_contains_distance(self):
        msg = _build_sns_message(SAMPLE_HOTSPOT)
        assert "2.5" in msg

    def test_contains_maps_link(self):
        msg = _build_sns_message(SAMPLE_HOTSPOT)
        assert "google.com/maps" in msg

    def test_contains_confidence_uppercased(self):
        msg = _build_sns_message(SAMPLE_HOTSPOT)
        assert "HIGH" in msg

    def test_contains_timestamp(self):
        msg = _build_sns_message(SAMPLE_HOTSPOT)
        assert "2024-03-15" in msg

    def test_contains_frp(self):
        msg = _build_sns_message(SAMPLE_HOTSPOT)
        assert "15.3" in msg

    def test_contains_hotspot_id(self):
        msg = _build_sns_message(SAMPLE_HOTSPOT)
        assert "abc12345abcd5678" in msg
