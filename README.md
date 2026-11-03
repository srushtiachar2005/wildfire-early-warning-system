# Wildfire Early-Warning + Emergency Notification System

A **production-ready serverless system** on AWS that periodically fetches
NASA FIRMS active fire data and sends real-time alerts when hotspots are
detected within a configurable radius of protected locations.

## Quick Start

1. **Get NASA FIRMS API key** — https://firms.modaps.eosdis.nasa.gov/api/
2. **Follow** `docs/DEPLOYMENT.md` step-by-step
3. **Run tests** with `pytest tests/ -v`

## Project Structure

```
wildfire-early-warning-system/
├── lambda/                   <- All Lambda source code (zip and deploy)
│   ├── lambda_handler.py     <- Entry point
│   ├── firms_client.py       <- NASA FIRMS API fetch
│   ├── hotspot_processor.py  <- CSV parsing + Haversine filter
│   ├── alert_manager.py      <- DynamoDB dedup + SNS + S3 write
│   ├── geo_utils.py          <- Haversine formula + spatial helpers
│   ├── utils.py              <- Config / protected location loader
│   └── requirements.txt      <- No external deps (boto3 built-in)
├── tests/                    <- pytest unit tests
│   ├── conftest.py
│   ├── test_geo_utils.py
│   ├── test_hotspot_processor.py
│   └── test_alert_manager.py
├── iam/                      <- IAM policy JSON files
├── eventbridge/              <- EventBridge rule configuration
├── cloudwatch/               <- CloudWatch alarm definitions
├── athena/                   <- Athena table DDL + sample queries
├── dashboard/
│   └── index.html            <- S3-hosted status dashboard
└── docs/
    ├── DEPLOYMENT.md         <- Full step-by-step AWS setup guide
    ├── ENV_VARS.md           <- Environment variable reference
    ├── ARCHITECTURE.md       <- Architecture diagram + DynamoDB schema
    └── TESTING.md            <- Testing guide
```

## AWS Services Used (all Free Tier compatible)

| Service      | Purpose                              |
|--------------|--------------------------------------|
| Lambda       | Core processing (Python 3.12)        |
| EventBridge  | 15-minute schedule trigger           |
| S3           | Raw CSV storage, summaries, dashboard|
| DynamoDB     | Alert deduplication + history        |
| SNS          | Email/SMS notifications              |
| CloudWatch   | Logs, metrics, alarms                |
| Athena       | Historical hotspot SQL analysis      |

## Data Source

NASA FIRMS (Fire Information for Resource Management System)
- VIIRS SNPP NRT — 375m resolution, ~3-hour latency
- MODIS NRT      — 1 km resolution, ~3-hour latency
- https://firms.modaps.eosdis.nasa.gov

## Setup notes
- Copy `env.json.example` to `env.json` and fill in your values.
- Set `FIRMS_BBOX` (e.g. `68,8,97,37` for India) to stay inside the S3 free tier.
- Follow `docs/DEPLOYMENT.md` (Windows PowerShell commands).
