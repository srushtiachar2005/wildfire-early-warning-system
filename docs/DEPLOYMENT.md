# Deployment Guide (Windows PowerShell, region ap-south-1)

Copy `env.json.example` to `env.json` and fill in your values before Step 8. Never commit `env.json`.

## 0. Local test
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r tests\requirements-test.txt
pytest tests\ -v
```

## 1. Prerequisites
AWS CLI v2 configured with `aws configure` (region `ap-south-1`), Python 3.12+, and a NASA FIRMS MAP key from https://firms.modaps.eosdis.nasa.gov/api/

```powershell
curl.exe "https://firms.modaps.eosdis.nasa.gov/api/area/csv/YOUR_KEY/VIIRS_SNPP_NRT/68,8,97,37/1"
```

## 2. Variables
```powershell
$env:AWS_REGION="ap-south-1"
$env:ACCOUNT_ID=(aws sts get-caller-identity --query Account --output text)
$env:BUCKET="wildfire-system-data-$($env:ACCOUNT_ID)"
```

## 3. S3 bucket
```powershell
aws s3api create-bucket --bucket $env:BUCKET --region $env:AWS_REGION --create-bucket-configuration LocationConstraint=$env:AWS_REGION
aws s3api put-bucket-lifecycle-configuration --bucket $env:BUCKET --lifecycle-configuration '{\"Rules\":[{\"ID\":\"expire-raw-csv\",\"Status\":\"Enabled\",\"Filter\":{\"Prefix\":\"raw/\"},\"Expiration\":{\"Days\":30}}]}'
```

## 4. DynamoDB
```powershell
aws dynamodb create-table --table-name wildfire_alerts --attribute-definitions AttributeName=location_id,AttributeType=S AttributeName=hotspot_id,AttributeType=S --key-schema AttributeName=location_id,KeyType=HASH AttributeName=hotspot_id,KeyType=RANGE --billing-mode PAY_PER_REQUEST
aws dynamodb update-time-to-live --table-name wildfire_alerts --time-to-live-specification "Enabled=true,AttributeName=ttl"
```

## 5. SNS (confirm the email you receive)
```powershell
$env:SNS_ARN=(aws sns create-topic --name wildfire-alerts-topic --query TopicArn --output text)
aws sns subscribe --topic-arn $env:SNS_ARN --protocol email --notification-endpoint you@email.com
```

## 6. IAM role
```powershell
aws iam create-role --role-name wildfire-lambda-role --assume-role-policy-document file://iam/trust_policy.json
aws iam put-role-policy --role-name wildfire-lambda-role --policy-name WildfireLambdaPolicy --policy-document file://iam/lambda_execution_policy.json
$env:ROLE_ARN=(aws iam get-role --role-name wildfire-lambda-role --query Role.Arn --output text)
```
Wait ~10 seconds before the next step.

## 7. Package and create Lambda
```powershell
Compress-Archive -Path lambda\*.py -DestinationPath wildfire-lambda.zip -Force
aws lambda create-function --function-name wildfire-early-warning --runtime python3.12 --role $env:ROLE_ARN --handler lambda_handler.lambda_handler --zip-file fileb://wildfire-lambda.zip --timeout 120 --memory-size 256
```

## 8. Environment variables
```powershell
Copy-Item env.json.example env.json
notepad env.json
aws lambda update-function-configuration --function-name wildfire-early-warning --environment file://env.json
```

## 9. Test invoke
```powershell
aws lambda invoke --function-name wildfire-early-warning --payload "{}" --cli-binary-format raw-in-base64-out response.json
type response.json
aws logs tail /aws/lambda/wildfire-early-warning --since 10m
```
To force a test alert, temporarily set `ALERT_RADIUS_KM=500` and `CONFIDENCE_THRESHOLD=low`, invoke twice, and confirm one email only (dedup).

## 10. Schedule
```powershell
aws events put-rule --name wildfire-15min-trigger --schedule-expression "rate(15 minutes)" --state ENABLED
aws events put-targets --rule wildfire-15min-trigger --targets "Id=1,Arn=arn:aws:lambda:$($env:AWS_REGION):$($env:ACCOUNT_ID):function:wildfire-early-warning"
aws lambda add-permission --function-name wildfire-early-warning --statement-id eventbridge-invoke --action lambda:InvokeFunction --principal events.amazonaws.com --source-arn "arn:aws:events:$($env:AWS_REGION):$($env:ACCOUNT_ID):rule/wildfire-15min-trigger"
```

## 11. Dashboard (optional)
Edit `SUMMARY_URL` in `dashboard/index.html` to your bucket URL first.
```powershell
aws s3api put-public-access-block --bucket $env:BUCKET --public-access-block-configuration BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false
(Get-Content iam\s3_bucket_policy.json) -replace 'ACCOUNT_ID',$env:ACCOUNT_ID | Set-Content bp.json -Encoding ascii
aws s3api put-bucket-policy --bucket $env:BUCKET --policy file://bp.json
aws s3api put-bucket-website --bucket $env:BUCKET --website-configuration '{\"IndexDocument\":{\"Suffix\":\"index.html\"}}'
aws s3 cp dashboard\index.html s3://$env:BUCKET/dashboard/index.html --content-type text/html
```
URL: `http://<bucket>.s3-website.ap-south-1.amazonaws.com/dashboard/index.html`

The dashboard reads the S3 REST URL, a different origin from the website URL, so add a CORS rule allowing GET from `*` on the bucket if it shows an error.

## 12. Alarms and Athena (optional)
Replace `us-east-1` and `ACCOUNT_ID` in `cloudwatch/alarms.json`, then run `aws cloudwatch put-metric-alarm` for each. In `athena/create_table.sql` replace `ACCOUNT_ID`.

## Update code
```powershell
Compress-Archive -Path lambda\*.py -DestinationPath wildfire-lambda.zip -Force
aws lambda update-function-code --function-name wildfire-early-warning --zip-file fileb://wildfire-lambda.zip
```

## Stop
```powershell
aws events disable-rule --name wildfire-15min-trigger
```
