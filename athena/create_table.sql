-- Athena external table over raw FIRMS CSV files in S3
-- Run once in Athena console or via AWS CLI after replacing ACCOUNT_ID

CREATE EXTERNAL TABLE IF NOT EXISTS firms_raw_hotspots (
    latitude    DOUBLE,
    longitude   DOUBLE,
    bright_ti4  DOUBLE,
    scan        DOUBLE,
    track       DOUBLE,
    acq_date    STRING,
    acq_time    STRING,
    satellite   STRING,
    instrument  STRING,
    confidence  STRING,
    version     STRING,
    bright_ti5  DOUBLE,
    frp         DOUBLE,
    daynight    STRING
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
LINES TERMINATED BY '\n'
STORED AS TEXTFILE
LOCATION 's3://wildfire-system-data-ACCOUNT_ID/raw/VIIRS_SNPP_NRT/'
TBLPROPERTIES ("skip.header.line.count"="1");
