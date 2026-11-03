"""
conftest.py
===========
Pytest configuration and shared fixtures.
"""
import sys
import os

# Ensure lambda/ directory is on the path for all test modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))

# Set required env vars for local testing
os.environ.setdefault("FIRMS_API_KEY",        "TEST_KEY")
os.environ.setdefault("S3_BUCKET",            "test-bucket")
os.environ.setdefault("SNS_TOPIC_ARN",        "arn:aws:sns:us-east-1:123456789:test")
os.environ.setdefault("DYNAMODB_TABLE",       "wildfire_alerts")
os.environ.setdefault("ALERT_RADIUS_KM",      "50")
os.environ.setdefault("CONFIDENCE_THRESHOLD", "low")
os.environ.setdefault("FIRMS_SOURCE",         "VIIRS_SNPP_NRT")
os.environ.setdefault("FIRMS_DAY_RANGE",      "1")
