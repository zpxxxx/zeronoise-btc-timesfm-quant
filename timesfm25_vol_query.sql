-- ZeroNoise BTC Quant — Free Starter Query
-- Google BigQuery AI.FORECAST using TimesFM 2.5 ($0 BigQuery Sandbox compatible)
--
-- Prerequisites:
--   1. Create dataset `quant` in your GCP project.
--   2. Populate table `quant.daily_vol` with closed UTC daily realized volatility:
--      Columns: `day` (TIMESTAMP), `realized_vol` (FLOAT64)
--      Formula: realized_vol = SQRT(SUM(POW(LN(close / prev_close), 2))) over 24 closed 1h bars.
--
-- Usage:
--   Replace `YOUR_PROJECT_ID` with your Google Cloud Project ID and run in BigQuery Console.

SELECT
  forecast_timestamp,
  ROUND(forecast_value * 100, 3) AS forecast_vol_pct,
  ROUND(prediction_interval_lower_bound * 100, 3) AS vol_low_90_pct,
  ROUND(prediction_interval_upper_bound * 100, 3) AS vol_high_90_pct,
  -- Volatility-Targeted Sizing Rule: 0.5% account risk / forecast_vol, capped at 1.0x (100% equity)
  ROUND(LEAST(1.0, 0.005 / NULLIF(forecast_value, 0)) * 100, 1) AS recommended_equity_pct
FROM
  AI.FORECAST(
    (
      SELECT
        day,
        realized_vol
      FROM `YOUR_PROJECT_ID.quant.daily_vol`
      WHERE realized_vol IS NOT NULL AND realized_vol > 0
      ORDER BY day ASC
    ),
    data_col => 'realized_vol',
    timestamp_col => 'day',
    model => 'TimesFM 2.5',
    horizon => 1,
    confidence_level => 0.90
  );
