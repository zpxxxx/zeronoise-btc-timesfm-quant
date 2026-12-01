# ZeroNoise BTC Quant — Google TimesFM 2.5 Volatility Sizing & Institutional Flow Tape (`BTCUSDT`)

[![Live BTC Tape](https://img.shields.io/badge/Live%20Tape-Auto--Updated%202x%2FDay-00d084?style=flat-square)](#live-institutional-btc-tape-auto-updated)
[![BigQuery Sandbox](https://img.shields.io/badge/BigQuery%20AI.FORECAST-%240%2Fmo%20Sandbox-4285F4?style=flat-square)](#quickstart-free-bigquery-timesfm-25-sql)
[![Telegram Channel](https://img.shields.io/badge/Telegram-@ZeroNoiseBTC-26A5E4?style=flat-square)](https://t.me/ZeroNoiseBTC)
[![License: MIT](https://img.shields.io/badge/Starter%20License-MIT-gray?style=flat-square)](LICENSE)

> **Stop using AI to guess crypto direction. Use Google `TimesFM 2.5` to forecast tomorrow's `BTCUSDT` volatility — and institutional flows to filter trades.**

Most retail bots burn accounts because they run lagging indicators (`EMA`, `RSI`, `Supertrend`) with fixed leverage during thin-liquidity cascades. **ZeroNoise BTC Quant** is a `$0/month` institutional data & risk desk built strictly for **`BTCUSDT`** combining:
1. **Google BigQuery `AI.FORECAST` (`TimesFM 2.5`)** on the free Sandbox tier (`$0/mo`, no credit card) to forecast **next-day realized volatility**.
2. **Institutional Flow Regime Filters**: US Spot Bitcoin ETF Daily Net Flows, Coinbase `BTC-USD` Spot Premium, and Binance Perp/Spot Volume Ratio.
3. **Volatility-Targeted Position Sizing**: `size = min(1.0, 0.005 / forecast_vol)` — risking `0.5%` equity per trade capped at `1x` leverage.

---

## Live Institutional BTC Tape (Auto-Updated)

<!-- LIVE_TAPE_START -->
*Last auto-updated via GitHub Actions: **`2026-12-01 04:00 UTC`** (Sources: Hyperliquid Perp, Binance Vision Spot, Coinbase Exchange, Bitbo US Spot ETFs)*

| Institutional Metric | Live Reading | Desk Interpretation |
| :--- | :---: | :--- |
| **BTCUSDT Price** | **`$60,532.0`** (`+0.19%` 24h) | Live perpetual tape |
| **US Spot BTC ETF (`2026-11-30`)** | **`-$456M`** (1D) \| **`-$3,092M`** (5D) | Institutional outflow regime |
| **Coinbase Spot Premium** | **`-0.154%`** | US spot selling discount |
| **Perp / Spot 24h Volume Ratio** | **`3.2x`** | Rule #5 Derivatives Trap: Watching |
| **Open Interest & 8h Funding** | **`38.2k BTC`** \| **`+0.0100%`** | Latest closed 1H Delta: `+280 BTC` |
| **7D Realized Vol & Target Sizing** | **`2.64%`** (`±$1,599`) | 1-Sigma: `$58,933`–`$62,131` \| Size: **`18.9%` eq** (`0.5% / vol`, cap `1x`) |
<!-- LIVE_TAPE_END -->

![Live BTC Institutional Tape](assets/live_btc_tape.png)

> **Live 4x/day Signal Alerts, 4-Layer Quant Theses & Verified `[SIM]` Ledger:**
> - **Free Telegram Channel:** [t.me/ZeroNoiseBTC](https://t.me/ZeroNoiseBTC)
> - **Free `$0+` TimesFM 2.5 Starter Pack (Gumroad):** [Download Free Starter](https://tiennduy.gumroad.com/l/tcbtfm)
> - **Full Production Quant Desk Repo (`$29`):** [Get Full Starter Kit v1.1](https://tiennduy.gumroad.com/l/twnga)
> - **Trade `BTCUSDT` Perpetuals (-10% Fee Rebate):** [Binance Futures Pro Link](https://www.binance.com/register?ref=1208504888)

---

## Verified Quantitative Benchmarks (`[SIM]`)

### 1. Walk-Forward Volatility Forecast Audit (365 Days, Zero Look-Ahead)
Evaluated out-of-sample on 365 closed UTC days of `BTCUSDT` hourly log-return realized volatility (`sqrt(sum(hourly_log_ret^2))`) inside BigQuery (`quant.timesfm_walkforward`):

| Forecasting Model | Out-of-Sample MAE | Improvement vs Naive |
| :--- | :---: | :---: |
| Naive (Yesterday's Vol) | `0.008391` | Baseline |
| 7-Day Moving Average | `0.007196` | `-14.2%` |
| **Google `TimesFM 2.5` (`AI.FORECAST`)** | **`0.005874`** | **`-30.0%` (`-18.4%` vs 7D MA)** |

### 2. 2-Year Binance Perpetual Walk-Forward Backtest (`[SIM]`)
Includes exact delta-position trading fees (`0.10%` per side) and historical 8-hour Binance Perpetual funding rate cashflows (`S3 Breakdown + S1 US Spot ETF Outflow` regime):

| Sizing Mode | 2Y Net Return (`[SIM]`) | Sharpe Ratio | Max Drawdown |
| :--- | :---: | :---: | :---: |
| `1x` Fixed Size | **`+56.06%`** | `0.95` | `-26.70%` |
| **Vol-Scaled (`0.5% / forecast_vol`, cap `1x`)** | **`+13.58%`** | **`0.99`** | **`-6.92%`** |

*Takeaway: Scaling position size inversely with predicted volatility slashes Max Drawdown by ~74% while pushing risk-adjusted Sharpe higher.*

---

## Quickstart: Free BigQuery `TimesFM 2.5` SQL

This public repo includes two free starter tools to get you running in under 5 minutes:
1. **[`timesfm25_vol_query.sql`](timesfm25_vol_query.sql)** — Run Google `TimesFM 2.5` directly inside BigQuery Sandbox (`$0/mo`) to forecast tomorrow's `BTCUSDT` realized volatility with 90% confidence intervals.
2. **[`vol_sizing_calculator.py`](vol_sizing_calculator.py)** — Convert any predicted daily volatility into exact `1-sigma` price bounds and position size (`0.5% / forecast_vol`, capped at `1x`).

```bash
python vol_sizing_calculator.py --price 60000 --vol 0.0174 --equity 10000 --risk 0.005
```

---

## Want the Complete Automated Quant Desk?

The full **[ZeroNoise BTC Quant Starter Kit (`$29`)](https://tiennduy.gumroad.com/l/twnga)** includes all 24 production modules:
- `data/refresh.py`: 2-year multi-source warehouse (Binance Perp/Spot, Funding, Coinbase Premium, Bitbo US Spot ETF Flows) with BigQuery Sandbox-safe upserts.
- `forecast/timesfm_bq.py` & `eval_timesfm.py`: Automated `TimesFM 2.5` daily runner + 365-day walk-forward evaluator.
- `factors/regime_rules.py` & `backtests/vol_sizing.py`: Full institutional regime factors (`S1`, `S3`, Coinbase Premium, Perp/Spot traps) + funding-adjusted backtester.
- `publish/`: Automated dark-mode chart renderer, 4-Layer Thesis generator, `[SIM]` PnL Card maker, anti-chase live signal auto-grader, Telegram Dual-Tier Free/VIP Bot, and Zero-Browser Multi-Social API Poster (Bluesky, Mastodon, Discord).

---

*Disclaimer: All backtests, volatility metrics, and live tracking ledgers are strictly `[SIM]` (paper simulation) for quantitative research and educational purposes only. Not financial advice (NFA).*
