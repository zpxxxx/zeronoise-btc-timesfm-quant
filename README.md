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
*Last auto-updated via GitHub Actions: **`2026-12-17 07:29 UTC`** (Sources: Binance Perp, Binance Spot, Coinbase Exchange, Bitbo US Spot ETFs)*

| Institutional Metric | Live Reading | Desk Interpretation |
| :--- | :---: | :--- |
| **BTCUSDT Price** | **`$45,236.5`** (`+2.21%` 24h) | Live perpetual tape |
| **US Spot BTC ETF (`2026-12-17`)** | **`+$1M`** (1D) \| **`-$694M`** (5D) | Institutional outflow regime |
| **Coinbase Spot Premium** | **`-0.132%`** | US spot selling discount |
| **Perp / Spot 24h Volume Ratio** | **`10.8x`** | Rule #5 Derivatives Trap: ACTIVE (`>10x` + `CB < -0.10%`) |
| **Open Interest & 8h Funding** | **`113.2k BTC`** \| **`+0.0081%`** | Latest closed 1H Delta: `+256 BTC` |
| **7D Realized Vol & Target Sizing** | **`3.11%`** (`±$1,406`) | 1-Sigma: `$43,830`–`$46,643` \| Size: **`16.1%` eq** (`0.5% / vol`, cap `1x`) |
<!-- LIVE_TAPE_END -->

![Live BTC Institutional Tape](assets/live_btc_tape.png)

> **Live 1-Min Graded `[SIM]` Ledger (Nov 27 – Dec 05):** **`10W - 2L` (`83.3%` WR) | `+16.81%` (`1x` Unlevered) | `+3.30%` Vol-Sized (`0.5%` risk/trade) | 4 Consecutive Wins** (Latest: `P-20261205-A` SHORT `$44,726.7 -> $42,894.4` Full TP2 in 26 min, `+2.87%` 1x).
> - **Free Telegram Channel:** [t.me/ZeroNoiseBTC](https://t.me/ZeroNoiseBTC)
> - **Free `$0+` TimesFM 2.5 Starter Pack (Gumroad):** [Download Free Starter](https://tiennduy.gumroad.com/l/tcbtfm)
> - **Full Production Quant Desk Repo (`$29` | `$19` Promo `FOUNDER19`):** [Get Full Starter Kit v1.1](https://tiennduy.gumroad.com/l/twnga/FOUNDER19)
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

### 3. Intraday `1H` Zero-Bias Audit (`17,628` Hourly Bars, `Entry = O[i]`)
When we moved from daily research to live `1H` execution (`0.20%` round-trip fee + `0.05%` stop-loss slippage, strictly causal closed-bar features `<= i-1` entering at next-bar open `O[i]`), two quantitative lessons stood out:
1. **Hard Intrabar Stop Loss (`0.95σ`) crushed `1H`-Close Stop Loss:** Waiting for a `1H` candle close exposed positions to violent intrabar spikes (worst single-trade loss `-5.61%`). Switching to immediate Hard Intrabar SL cut worst loss to **`-3.20%`** and doubled Short-side `1x` return (`+22.28% → +44.50%` `[SIM]`).
2. **Single-Day ETF Flow (`1D`) had negative forward `24h` edge on Longs due to 1-day reporting lag (`-0.113%` avg `+24h`):** Replacing lagged `1D` ETF rules (`A0`) with **`5D` cumulative ETF regime + real-time Coinbase Premium + `72h` price structure (`A1`)** delivered clean gains across both Year 1 and Year 2:

| Intraday `1H` Engine (`17,628` bars, Zero-Bias `Entry = O[i]`) | Trades (`S`/`L`) | Winrate | Profit Factor | 2Y Net `1x` (`Y1` / `Y2`) | Max DD (`1x`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `A0` Legacy (`1D/3D` ETF + `CB Prem`) | `224` (`134S`/`90L`) | `57.1%` | `1.17` | `+28.5%` (`+2.9%` / `+25.7%`) | `-21.4%` |
| **`A1` Upgraded (`5D` ETF + `CB Prem` + `72h` Bull)** | **`241`** (`136S`/`105L`) | **`61.8%`** | **`1.35`** | **`+59.4%`** (`+13.6%` / `+45.9%`) | **`-17.8%`** |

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

The full **[ZeroNoise BTC Quant Starter Kit (`$29`)](https://tiennduy.gumroad.com/l/twnga)** includes all 27 production modules (`v1.1`):
- `data/refresh.py`: 2-year multi-source warehouse (Binance Perp/Spot, Funding, Coinbase Premium, Bitbo US Spot ETF Flows) with BigQuery Sandbox-safe upserts.
- `forecast/timesfm_bq.py` & `eval_timesfm.py`: Automated `TimesFM 2.5` daily runner + 365-day walk-forward evaluator.
- `factors/regime_rules.py` & `backtests/vol_sizing.py`: Full institutional regime factors (`S1`, `S3`, Coinbase Premium, Perp/Spot traps) + funding-adjusted backtester.
- `publish/`: Automated dark-mode chart renderer, 4-Layer Thesis generator, `[SIM]` PnL Card maker, `A1` Hard-SL live signal auto-grader (10-min Watcher), Telegram Dual-Tier Free/VIP Bot (with 3-retry backoff), Binance Square OpenAPI, Dev.to SEO, and Bluesky/Mastodon/Discord posters.

---

*Disclaimer: All backtests, volatility metrics, and live tracking ledgers are strictly `[SIM]` (paper simulation) for quantitative research and educational purposes only. Not financial advice (NFA).*
