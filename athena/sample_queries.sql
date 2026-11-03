-- ─────────────────────────────────────────────────────────────────────
-- Sample Athena queries for wildfire hotspot analysis
-- Replace ACCOUNT_ID and adjust dates as needed
-- ─────────────────────────────────────────────────────────────────────

-- 1. Top 10 highest FRP hotspots today
SELECT latitude, longitude, frp, confidence, acq_date, acq_time
FROM firms_raw_hotspots
WHERE acq_date = CAST(current_date AS VARCHAR)
ORDER BY frp DESC
LIMIT 10;

-- 2. Daily hotspot counts by confidence level
SELECT acq_date,
       confidence,
       COUNT(*) AS hotspot_count
FROM firms_raw_hotspots
GROUP BY acq_date, confidence
ORDER BY acq_date DESC, hotspot_count DESC;

-- 3. Hotspots within bounding box (India)
SELECT latitude, longitude, frp, acq_date, confidence
FROM firms_raw_hotspots
WHERE latitude  BETWEEN 8.0  AND 37.0
  AND longitude BETWEEN 68.0 AND 97.0
  AND acq_date >= DATE_FORMAT(date_add('day', -7, current_date), '%Y-%m-%d')
ORDER BY frp DESC;

-- 4. Monthly hotspot trend
SELECT DATE_FORMAT(DATE_PARSE(acq_date, '%Y-%m-%d'), '%Y-%m') AS month,
       COUNT(*) AS total_hotspots,
       AVG(frp) AS avg_frp
FROM firms_raw_hotspots
GROUP BY 1
ORDER BY 1 DESC;
