"""
alert_manager.py
================
Handles deduplication (DynamoDB), SNS alert publishing,
and per-alert JSON persistence to S3.
"""

import json
import logging
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

# Auto-expire DynamoDB records after 90 days (TTL attribute)
ALERT_TTL_SECONDS = 90 * 24 * 3600


def process_alerts(hotspots: list, table_name: str, sns_topic_arn: str,
                   s3_bucket: str, run_id: str) -> int:
    """
    For each nearby hotspot:
      1. Check DynamoDB — skip if already notified (deduplication)
      2. Publish SNS alert message
      3. Write DynamoDB record with notified_flag=True
      4. Write per-alert JSON to S3

    Returns:
        Count of new alerts sent in this invocation.
    """
    dynamodb = boto3.resource("dynamodb")
    table    = dynamodb.Table(table_name)
    sns      = boto3.client("sns")
    s3       = boto3.client("s3")

    alerts_sent = 0

    for hs in hotspots:
        location_id = hs["location_id"]
        hotspot_id  = hs["hotspot_id"]

        # ── 1. Deduplication ─────────────────────────────────────────────────
        if _is_already_notified(table, location_id, hotspot_id):
            logger.info(f"Duplicate skipped: {hotspot_id} @ {location_id}")
            continue

        # ── 2. Publish SNS alert ─────────────────────────────────────────────
        try:
            subject = (
                f"WILDFIRE ALERT - {hs['nearest_location']['name']} "
                f"({hs['nearest_location']['distance_km']:.1f} km)"
            )[:100]  # SNS subject cap = 100 chars

            sns.publish(
                TopicArn=sns_topic_arn,
                Subject=subject,
                Message=_build_sns_message(hs),
            )
            logger.info(f"SNS alert published: hotspot={hotspot_id}")

        except ClientError as exc:
            logger.error(f"SNS publish failed for {hotspot_id}: {exc}")
            continue  # Do NOT write DynamoDB if notification failed

        # ── 3. Write DynamoDB record ─────────────────────────────────────────
        _write_dynamodb_record(table, hs, run_id)

        # ── 4. Write alert JSON to S3 ────────────────────────────────────────
        _write_alert_to_s3(s3, s3_bucket, hs)

        alerts_sent += 1

    logger.info(f"process_alerts done: {alerts_sent} new alerts sent.")
    return alerts_sent


def _is_already_notified(table, location_id: str, hotspot_id: str) -> bool:
    """
    O(1) DynamoDB GetItem check using composite primary key.
    Returns False on any error (safer to re-notify than to miss an alert).
    """
    try:
        resp = table.get_item(
            Key={"location_id": location_id, "hotspot_id": hotspot_id},
            ProjectionExpression="notified_flag",
        )
        item = resp.get("Item")
        return bool(item and item.get("notified_flag"))
    except ClientError as exc:
        logger.warning(
            f"DynamoDB GetItem failed ({location_id}/{hotspot_id}): {exc}. "
            "Treating as new alert to prevent missed notifications."
        )
        return False


def _write_dynamodb_record(table, hs: dict, run_id: str) -> None:
    """
    Persist alert record to DynamoDB.
    Uses ConditionExpression to guard against race conditions in concurrent
    Lambda executions (EventBridge can occasionally fire twice).
    """
    nearest   = hs["nearest_location"]
    ttl_epoch = int(datetime.now(timezone.utc).timestamp()) + ALERT_TTL_SECONDS

    item = {
        "location_id":   hs["location_id"],
        "hotspot_id":    hs["hotspot_id"],
        "timestamp":     hs["timestamp"],
        "latitude":      str(hs["latitude"]),
        "longitude":     str(hs["longitude"]),
        "confidence":    hs["confidence"],
        "source":        hs["source"],
        "frp":           str(hs["frp"]),
        "distance_km":   str(nearest["distance_km"]),
        "location_name": nearest["name"],
        "notified_flag": True,
        "run_id":        run_id,
        "maps_link":     hs["maps_link"],
        "ttl":           ttl_epoch,
    }

    try:
        table.put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(hotspot_id)",
        )
        logger.info(f"DynamoDB record written: {hs['location_id']}/{hs['hotspot_id']}")
    except ClientError as exc:
        code = exc.response["Error"]["Code"]
        if code == "ConditionalCheckFailedException":
            logger.info(f"Concurrent write guard: {hs['hotspot_id']} already exists.")
        else:
            logger.error(f"DynamoDB PutItem failed: {exc}")
            raise


def _write_alert_to_s3(s3_client, bucket: str, hs: dict) -> None:
    """Write per-alert detail JSON to S3 under alerts/YYYY/MM/DD/."""
    date_str = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    key      = f"alerts/{date_str}/alert-{hs['hotspot_id']}.json"
    try:
        s3_client.put_object(
            Bucket=bucket,
            Key=key,
            Body=json.dumps(hs, indent=2, default=str).encode("utf-8"),
            ContentType="application/json",
        )
        logger.info(f"Alert JSON written -> s3://{bucket}/{key}")
    except ClientError as exc:
        logger.warning(f"Alert S3 write failed ({key}): {exc}")


def _build_sns_message(hs: dict) -> str:
    """
    Build human-readable SNS alert message.
    Includes location, distance, time, confidence, FRP, coords, and Maps link.
    """
    n  = hs["nearest_location"]
    return f"""
WILDFIRE EARLY WARNING ALERT
==============================

Protected Location : {n["name"]}
Distance from Site : {n["distance_km"]:.1f} km
Detection Time (UTC): {hs["timestamp"]}
Confidence Level   : {hs["confidence"].upper()}
Fire Source        : {hs["source"]}
Fire Radiative Pwr : {hs["frp"]:.1f} MW
Coordinates        : {hs["latitude"]:.4f} N, {hs["longitude"]:.4f} E

View on Google Maps:
{hs["maps_link"]}

This is an automated alert from the Wildfire Early-Warning System.
Please verify with local fire authorities before taking action.

Hotspot ID : {hs["hotspot_id"]}
Data Source: NASA FIRMS  |  https://firms.modaps.eosdis.nasa.gov
""".strip()
