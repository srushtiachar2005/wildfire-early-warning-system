"""
firms_client.py
===============
Fetches NASA FIRMS active fire CSV data and stores raw snapshots to S3.

Supported sources:
  VIIRS_SNPP_NRT    - 375 m resolution, near real-time (recommended)
  VIIRS_NOAA20_NRT  - 375 m resolution, near real-time
  MODIS_NRT         - 1 km resolution, near real-time

API docs  : https://firms.modaps.eosdis.nasa.gov/api/
Free key  : https://firms.modaps.eosdis.nasa.gov/api/area/
"""

import logging
import os
import urllib.request
import urllib.error
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

FIRMS_BASE_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"

# Regional bounding boxes (west, south, east, north).
# Narrow from WORLD to a specific region to reduce payload 90%+.
BBOX_WORLD      = "-180,-90,180,90"
BBOX_INDIA      = "68,8,97,37"
BBOX_WESTERN_US = "-125,32,-114,42"
BBOX_SE_AUS     = "140,-39,154,-28"
BBOX_BRAZIL     = "-74,-33,-34,5"
BBOX_EUROPE     = "-10,35,40,72"

DEFAULT_BBOX = os.environ.get("FIRMS_BBOX", BBOX_WORLD)


def build_firms_url(api_key: str, source: str,
                    day_range: int, bbox: str = DEFAULT_BBOX) -> str:
    """
    Construct NASA FIRMS CSV endpoint URL.
    Format: /api/area/csv/{key}/{source}/{bbox}/{day_range}
    """
    url = f"{FIRMS_BASE_URL}/{api_key}/{source}/{bbox}/{day_range}"
    logger.info(f"FIRMS URL: {FIRMS_BASE_URL}/[REDACTED]/{source}/{bbox}/{day_range}")
    return url


def fetch_firms_data(api_key: str, source: str,
                     day_range: int, bucket: str) -> tuple:
    """
    Fetch active fire CSV from NASA FIRMS.

    Returns:
        (csv_content: str, s3_key: str)

    Raises:
        urllib.error.HTTPError, urllib.error.URLError, ValueError
    """
    url       = build_firms_url(api_key, source, day_range)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    s3_key    = f"raw/{source}/{timestamp}.csv"

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "WildfireEarlyWarningSystem/1.0 (AWS Lambda Python 3.12)"},
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            if resp.status != 200:
                raise ValueError(f"Unexpected HTTP {resp.status} from FIRMS API.")
            raw_bytes = resp.read()
    except urllib.error.HTTPError as exc:
        logger.error(f"FIRMS HTTP error: {exc.code} {exc.reason}")
        raise
    except urllib.error.URLError as exc:
        logger.error(f"FIRMS network error: {exc.reason}")
        raise

    csv_content = raw_bytes.decode("utf-8", errors="replace")

    if len(csv_content.strip()) < 50:
        raise ValueError(
            f"FIRMS response too short ({len(csv_content)} bytes). "
            "Check API key and source name."
        )

    row_count = len(csv_content.splitlines()) - 1
    logger.info(f"FIRMS: {row_count} hotspot rows received (source={source}).")
    return csv_content, s3_key


def save_raw_csv_to_s3(csv_content: str, s3_key: str, bucket: str) -> None:
    """
    Upload raw FIRMS CSV snapshot to S3 for audit trail and Athena queries.
    A 90-day S3 lifecycle rule (set via AWS CLI) auto-expires these files.
    """
    s3 = boto3.client("s3")
    try:
        s3.put_object(
            Bucket=bucket,
            Key=s3_key,
            Body=csv_content.encode("utf-8"),
            ContentType="text/csv",
            Metadata={"source": "nasa-firms", "type": "raw-hotspot-csv"},
        )
        logger.info(f"Raw CSV uploaded -> s3://{bucket}/{s3_key}")
    except ClientError as exc:
        logger.error(f"S3 PutObject failed (key={s3_key}): {exc}")
        raise
