"""
lambda_handler.py
=================
Wildfire Early-Warning + Emergency Notification System
AWS Lambda Entry Point  —  Python 3.12

Triggered by EventBridge every 15 minutes.
Orchestrates: fetch -> store -> parse -> filter -> deduplicate -> alert -> log
"""

import json
import logging
import os
import traceback
from datetime import datetime, timezone

from firms_client import fetch_firms_data, save_raw_csv_to_s3
from hotspot_processor import parse_and_filter_hotspots
from alert_manager import process_alerts
from utils import get_protected_locations

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ── Environment Variables (set in Lambda console / IaC) ───────────────────────
FIRMS_API_KEY        = os.environ["FIRMS_API_KEY"]
S3_BUCKET            = os.environ["S3_BUCKET"]
SNS_TOPIC_ARN        = os.environ["SNS_TOPIC_ARN"]
DYNAMODB_TABLE       = os.environ["DYNAMODB_TABLE"]
ALERT_RADIUS_KM      = float(os.environ.get("ALERT_RADIUS_KM", "50"))
CONFIDENCE_THRESHOLD = os.environ.get("CONFIDENCE_THRESHOLD", "nominal")
FIRMS_SOURCE         = os.environ.get("FIRMS_SOURCE", "VIIRS_SNPP_NRT")
FIRMS_DAY_RANGE      = int(os.environ.get("FIRMS_DAY_RANGE", "1"))


def lambda_handler(event, context):
    """Main Lambda entry point invoked by EventBridge every 15 minutes."""
    run_id   = context.aws_request_id if context else "local-test"
    run_time = datetime.now(timezone.utc).isoformat()

    logger.info(json.dumps({
        "event":                "lambda_start",
        "run_id":               run_id,
        "run_time":             run_time,
        "radius_km":            ALERT_RADIUS_KM,
        "confidence_threshold": CONFIDENCE_THRESHOLD,
        "firms_source":         FIRMS_SOURCE,
    }))

    summary = {
        "run_id":                  run_id,
        "run_time":                run_time,
        "hotspots_fetched":        0,
        "hotspots_near_protected": 0,
        "new_alerts_sent":         0,
        "errors":                  [],
    }

    try:
        # 1. Load protected locations
        protected_locations = get_protected_locations()
        logger.info(f"Loaded {len(protected_locations)} protected locations.")

        # 2. Fetch raw CSV from NASA FIRMS API
        csv_content, s3_key = fetch_firms_data(
            api_key=FIRMS_API_KEY, source=FIRMS_SOURCE,
            day_range=FIRMS_DAY_RANGE, bucket=S3_BUCKET,
        )
        save_raw_csv_to_s3(csv_content, s3_key, S3_BUCKET)
        logger.info(f"Raw CSV stored -> s3://{S3_BUCKET}/{s3_key}")

        # 3. Parse CSV and spatially filter hotspots
        nearby_hotspots = parse_and_filter_hotspots(
            csv_content=csv_content,
            protected_locations=protected_locations,
            radius_km=ALERT_RADIUS_KM,
            confidence_threshold=CONFIDENCE_THRESHOLD,
        )
        summary["hotspots_fetched"]        = max(0, len(csv_content.splitlines()) - 1)
        summary["hotspots_near_protected"] = len(nearby_hotspots)

        # 4. Deduplicate, notify, persist
        summary["new_alerts_sent"] = process_alerts(
            hotspots=nearby_hotspots,
            table_name=DYNAMODB_TABLE,
            sns_topic_arn=SNS_TOPIC_ARN,
            s3_bucket=S3_BUCKET,
            run_id=run_id,
        )

    except Exception as exc:
        logger.error(f"Critical failure:\n{traceback.format_exc()}")
        summary["errors"].append(str(exc))
        raise  # Re-raise -> Lambda marks FAILED -> EventBridge retry

    finally:
        _write_run_summary(summary, S3_BUCKET)

    logger.info(json.dumps({"event": "lambda_complete", "summary": summary}))
    return {"statusCode": 200, "body": json.dumps(summary)}


def _write_run_summary(summary: dict, bucket: str) -> None:
    """Write run summary JSON to S3 for dashboard and Athena."""
    import boto3
    s3         = boto3.client("s3")
    date_str   = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    key        = f"summaries/{date_str}/{summary['run_id']}.json"
    latest_key = "summaries/latest.json"
    payload    = json.dumps(summary, indent=2).encode("utf-8")
    try:
        s3.put_object(Bucket=bucket, Key=key,        Body=payload, ContentType="application/json")
        s3.put_object(Bucket=bucket, Key=latest_key, Body=payload, ContentType="application/json")
        logger.info(f"Summary written -> s3://{bucket}/{key}")
    except Exception as exc:
        logger.error(f"Failed to write run summary: {exc}")
