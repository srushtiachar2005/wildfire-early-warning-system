# Wildfire Early-Warning System — Architecture

## High-Level Flow

```
EventBridge Scheduler (every 15 min)
         |
         v
  +------+--------+      HTTPS GET      +------------------------+
  |  AWS Lambda   | ------------------> | NASA FIRMS API         |
  |  Python 3.12  | <------------------ | VIIRS / MODIS NRT CSV  |
  +------+--------+                     +------------------------+
         |
   +-----+-------+----------+------------------+
   |             |          |                  |
   v             v          v                  v
+------+   +---------+  +------+       +-------------+
|  S3  |   |DynamoDB |  | SNS  |       | CloudWatch  |
|      |   |wildfire |  |Topic |       | Logs+Alarms |
| raw/ |   |_alerts  |  |      |       +-------------+
| sum/ |   |(dedup)  |  |Email |
| dash/|   +---------+  | SMS  |
+--+---+                +------+
   |
   v
S3 Static Website
(HTML Dashboard polls
 summaries/latest.json)
```

## S3 Bucket Layout

```
wildfire-system-data-{account}/
├── raw/
│   └── VIIRS_SNPP_NRT/
│       └── 20240315T143000Z.csv     <- Raw FIRMS snapshots (90-day lifecycle)
├── summaries/
│   ├── latest.json                  <- Dashboard polling target
│   └── 2024/03/15/{run_id}.json     <- Per-run history
├── alerts/
│   └── 2024/03/15/
│       └── alert-{hotspot_id}.json  <- Per-alert detail
└── dashboard/
    └── index.html                   <- Static website
```

## DynamoDB Schema

Table: `wildfire_alerts`

| Attribute      | Type    | Key          | Description                        |
|----------------|---------|------------- |------------------------------------|
| location_id    | String  | Partition Key| Protected location identifier      |
| hotspot_id     | String  | Sort Key     | SHA-256 hash of lat/lon/time       |
| timestamp      | String  |              | ISO-8601 UTC detection time        |
| latitude       | String  |              | Hotspot latitude (decimal degrees) |
| longitude      | String  |              | Hotspot longitude                  |
| confidence     | String  |              | low / nominal / high               |
| source         | String  |              | VIIRS_SNPP_NRT / MODIS_NRT         |
| frp            | String  |              | Fire Radiative Power (MW)          |
| distance_km    | String  |              | Distance from protected location   |
| location_name  | String  |              | Human-readable location name       |
| notified_flag  | Boolean |              | True once SNS alert sent           |
| run_id         | String  |              | Lambda invocation request ID       |
| maps_link      | String  |              | Google Maps URL                    |
| ttl            | Number  |              | Unix epoch for auto-expiry (90d)   |

## Cost Estimate (AWS Free Tier)

| Service     | Free Tier                    | This System             | Cost     |
|-------------|------------------------------|-------------------------|----------|
| Lambda      | 1M invocations, 400K GB-sec  | ~2,880 invocations/mo   | $0       |
| EventBridge | 14M events/mo                | 2,880 events/mo         | $0       |
| DynamoDB    | 25 GB, 25 RCU/WCU            | < 1 GB                  | $0       |
| S3          | 5 GB, 20K GET, 2K PUT        | ~0.6 GB/mo with India bbox (world bbox ~6.5 GB/mo exceeds free tier) | $0 |
| SNS         | 1M publishes, 1K email/mo    | < 100 alerts typical    | $0       |
| CloudWatch  | 5 GB ingestion               | ~50 MB/mo               | $0       |

**Total: $0/month on AWS Free Tier**
Note: SMS via SNS is ~$0.00645/msg. Use email to remain free.
