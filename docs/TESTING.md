# Testing Guide

## Run All Unit Tests
```bash
pip install pytest
pytest tests/ -v
```

## Run Specific Test File
```bash
pytest tests/test_geo_utils.py -v
pytest tests/test_hotspot_processor.py -v
pytest tests/test_alert_manager.py -v
```

## Test with Coverage
```bash
pip install pytest-cov
pytest tests/ --cov=lambda --cov-report=term-missing
```

## Manual Lambda Invocation (AWS Console)
Use this test event JSON in the Lambda console:
```json
{}
```

## Manual Lambda Invocation (AWS CLI)
```bash
aws lambda invoke \
  --function-name wildfire-early-warning \
  --payload '{}' \
  --cli-binary-format raw-in-base64-out \
  response.json && cat response.json
```

## Test FIRMS API Key
```bash
# Replace YOUR_KEY with your actual FIRMS MAP key
curl "https://firms.modaps.eosdis.nasa.gov/api/area/csv/YOUR_KEY/VIIRS_SNPP_NRT/68,8,97,37/1"
```

## Verify DynamoDB Records
```bash
aws dynamodb scan --table-name wildfire_alerts
```

## Check SNS Subscription
```bash
aws sns list-subscriptions-by-topic --topic-arn YOUR_SNS_ARN
```
