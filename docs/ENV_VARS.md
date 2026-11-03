# Lambda Environment Variables Reference

| Variable               | Required | Default           | Description                                                              |
|------------------------|----------|-------------------|--------------------------------------------------------------------------|
| `FIRMS_API_KEY`        | YES      | —                 | NASA FIRMS MAP key. Register free at firms.modaps.eosdis.nasa.gov        |
| `S3_BUCKET`            | YES      | —                 | S3 bucket name for raw CSV, summaries, and alerts                        |
| `SNS_TOPIC_ARN`        | YES      | —                 | Full ARN of your SNS topic, e.g. arn:aws:sns:us-east-1:123456789:topic  |
| `DYNAMODB_TABLE`       | YES      | —                 | DynamoDB table name (wildfire_alerts)                                    |
| `ALERT_RADIUS_KM`      | No       | `50`              | Radius in km for hotspot detection around protected locations            |
| `CONFIDENCE_THRESHOLD` | No       | `nominal`         | Minimum confidence: `low` / `nominal` / `high`                          |
| `FIRMS_SOURCE`         | No       | `VIIRS_SNPP_NRT`  | FIRMS data product: `VIIRS_SNPP_NRT`, `VIIRS_NOAA20_NRT`, `MODIS_NRT`  |
| `FIRMS_DAY_RANGE`      | No       | `1`               | Days of near-real-time data to fetch (1–10)                             |
| `FIRMS_BBOX`           | No       | `-180,-90,180,90` | Bounding box `west,south,east,north`. Use `68,8,97,37` for India to cut S3 usage ~90% |
| `PROTECTED_LOCATIONS`  | No       | Built-in defaults | JSON array: `[{"id":"X","name":"Y","lat":0.0,"lon":0.0}]`               |

## Example Protected Locations JSON
```json
[
  {"id": "LOC001", "name": "Bandipur Tiger Reserve, India",   "lat": 11.6693,  "lon":  76.6327},
  {"id": "LOC002", "name": "Yosemite National Park, USA",     "lat": 37.8651,  "lon": -119.5383},
  {"id": "LOC003", "name": "Amazon Rainforest, Brazil",       "lat": -3.1190,  "lon":  -60.0217},
  {"id": "LOC004", "name": "Black Forest, Germany",           "lat": 48.3705,  "lon":    8.1000},
  {"id": "LOC005", "name": "Blue Mountains, Australia",       "lat": -33.7022, "lon":  150.3103}
]
```
