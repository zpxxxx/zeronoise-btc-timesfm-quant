"""
ZeroNoise BTC Quant — GitHub Actions Live Institutional Tape & Dark-Mode Chart Updater
Runs 100% autonomously on GitHub Actions ($0/mo, zero API keys, zero browser).

Includes US-IP-safe automatic fallbacks (`data-api.binance.vision` & `api.hyperliquid.xyz`)
in case GitHub's Azure US runner encounters HTTP 451 on primary Binance Futures endpoints.
"""

from __future__ import annotations

import datetime
import math
import re
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import requests

# Prevent matplotlib from interpreting pairs of `$` (e.g. $59,500 ... $M) as LaTeX math
plt.rcParams["text.parse_math"] = False

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
CHART_PATH = ASSETS_DIR / "live_btc_tape.png"
README_PATH = REPO_ROOT / "README.md"

HEADERS = {"User-Agent": "zeronoise-btc-quant-github-tape/1.0"}
BITBO_ETF_URL = "https://bitbo.io/treasuries/etf-flows/"


def get_json(url: str, params: dict | None = None, retries: int = 3) -> dict | list:
    last_exc = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(0.8 * (2 ** attempt))
    raise RuntimeError(f"GET {url} failed: {last_exc}")


def fetch_spot_and_klines() -> tuple[dict, pd.DataFrame, str]:
    """Fetch Spot 24h ticker + 168h (7D) 1h klines with automatic Binance Vision US-safe mirror."""
    for base, label in [
        ("https://api.binance.com", "Binance Spot"),
        ("https://data-api.binance.vision", "Binance Vision Spot"),
    ]:
        try:
            t24 = get_json(f"{base}/api/v3/ticker/24hr", {"symbol": "BTCUSDT"}, retries=2)
            k1h = get_json(f"{base}/api/v3/klines", {"symbol": "BTCUSDT", "interval": "1h", "limit": 192}, retries=2)
            rows = []
            for k in k1h:
                vol = float(k[5])
                tbv = float(k[9])
                rows.append({
                    "ts": pd.to_datetime(int(k[0]), unit="ms", utc=True),
                    "open": float(k[1]),
                    "high": float(k[2]),
                    "low": float(k[3]),
                    "close": float(k[4]),
                    "vol": vol,
                    "delta": 2.0 * tbv - vol,
                })
            return t24, pd.DataFrame(rows), label
        except Exception as exc:
            print(f"[Fallback] {label} unavailable ({exc})")
    raise RuntimeError("Unable to fetch BTCUSDT spot data from any endpoint.")


def fetch_perp_metrics(spot_price: float, spot_qvol: float, spot_klines: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Fetch Perp 24h, OI, Funding, and Perp 1h klines; fall back to Hyperliquid on US runners."""
    try:
        p24 = get_json("https://fapi.binance.com/fapi/v1/ticker/24hr", {"symbol": "BTCUSDT"}, retries=2)
        prem = get_json("https://fapi.binance.com/fapi/v1/premiumIndex", {"symbol": "BTCUSDT"}, retries=2)
        oi = get_json("https://fapi.binance.com/fapi/v1/openInterest", {"symbol": "BTCUSDT"}, retries=2)
        k1h = get_json("https://fapi.binance.com/fapi/v1/klines", {"symbol": "BTCUSDT", "interval": "1h", "limit": 192}, retries=2)
        rows = []
        for k in k1h:
            vol = float(k[5])
            tbv = float(k[9])
            rows.append({
                "ts": pd.to_datetime(int(k[0]), unit="ms", utc=True),
                "open": float(k[1]),
                "high": float(k[2]),
                "low": float(k[3]),
                "close": float(k[4]),
                "vol": vol,
                "delta": 2.0 * tbv - vol,
            })
        perp_qvol = float(p24["quoteVolume"])
        return {
            "perp_price": float(p24["lastPrice"]),
            "chg_24h": float(p24["priceChangePercent"]),
            "perp_qvol": perp_qvol,
            "vol_ratio": perp_qvol / spot_qvol if spot_qvol > 0 else 0.0,
            "funding_pct": float(prem["lastFundingRate"]) * 100.0,
            "oi_btc": float(oi["openInterest"]),
            "perp_source": "Binance Perp",
        }, pd.DataFrame(rows)
    except Exception as exc:
        print(f"[Fallback] Binance Futures unavailable ({exc}); switching to Hyperliquid Perp...")

    # Fallback: Hyperliquid global public info API (works seamlessly on US GitHub runners)
    resp = requests.post(
        "https://api.hyperliquid.xyz/info",
        json={"type": "metaAndAssetCtxs"},
        headers=HEADERS,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    universe = data[0]["universe"]
    ctxs = data[1]
    btc_idx = next(i for i, a in enumerate(universe) if a["name"] == "BTC")
    ctx = ctxs[btc_idx]
    perp_p = float(ctx["markPx"])
    prev_p = float(ctx["prevDayPx"])
    perp_qvol = float(ctx["dayNtlVlm"])
    return {
        "perp_price": perp_p,
        "chg_24h": ((perp_p - prev_p) / prev_p * 100.0) if prev_p > 0 else 0.0,
        "perp_qvol": perp_qvol,
        "vol_ratio": perp_qvol / spot_qvol if spot_qvol > 0 else 0.0,
        "funding_pct": float(ctx["funding"]) * 800.0,  # convert 1h rate to 8h equivalent %
        "oi_btc": float(ctx["openInterest"]),
        "perp_source": "Hyperliquid Perp",
    }, spot_klines.copy()


def fetch_coinbase_price() -> float:
    tick = get_json("https://api.exchange.coinbase.com/products/BTC-USD/ticker")
    return float(tick["price"])


def fetch_etf_flows(btc_price_fallback: float) -> pd.DataFrame:
    """Parse Total US Spot Bitcoin ETF daily net flows from Bitbo public page (zero API key)."""
    resp = requests.get(BITBO_ETF_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    resp.raise_for_status()
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", resp.text, re.S)
    if not scripts:
        return pd.DataFrame(columns=["day", "etf_btc", "etf_usd_m"])

    big = max(scripts, key=len)
    end_idx = big.find("const mergedHistoryBtc")
    start_idx = big.rfind("const historyBtc", 0, end_idx)
    if start_idx == -1 or end_idx == -1:
        return pd.DataFrame(columns=["day", "etf_btc", "etf_usd_m"])

    block = big[start_idx:end_idx]
    pairs = re.findall(r"getPreviousBusinessDay\((\d+)\)\s*,\s*truncate\(\s*([-0-9.]+)", block)
    if not pairs:
        return pd.DataFrame(columns=["day", "etf_btc", "etf_usd_m"])

    rows = []
    for ts_str, btc_str in pairs:
        dt = datetime.datetime.fromtimestamp(int(ts_str) / 1000.0, datetime.timezone.utc)
        wd = dt.weekday()
        delta = 2 if wd == 6 else (3 if wd == 0 else 1)
        bday = (dt - datetime.timedelta(days=delta)).replace(hour=0, minute=0, second=0, microsecond=0)
        rows.append((bday, float(btc_str)))

    etf = pd.DataFrame(rows, columns=["day", "etf_btc"])
    etf["day"] = pd.to_datetime(etf["day"], utc=True)
    etf = etf.groupby("day", as_index=False)["etf_btc"].sum().sort_values("day").tail(30).reset_index(drop=True)

    # Fetch daily BTC closes via Binance Vision (US-safe) to convert recent ETF BTC flows accurately to USD $M
    try:
        d1 = get_json("https://data-api.binance.vision/api/v3/klines", {"symbol": "BTCUSDT", "interval": "1d", "limit": 60})
        px = pd.DataFrame({
            "day": [pd.to_datetime(int(r[0]), unit="ms", utc=True).floor("D") for r in d1],
            "close": [float(r[4]) for r in d1],
        })
        etf = etf.merge(px, on="day", how="left")
        etf["close"] = etf["close"].ffill().bfill().fillna(btc_price_fallback)
    except Exception:
        etf["close"] = btc_price_fallback

    etf["etf_usd_m"] = (etf["etf_btc"] * etf["close"]) / 1e6
    return etf


def compute_7d_realized_vol(k1h: pd.DataFrame) -> float:
    """Compute 7-day average closed-UTC daily realized volatility as live public proxy."""
    df = k1h.sort_values("ts").copy()
    df["log_ret"] = np.log(df["close"] / df["close"].shift(1))
    df["day"] = df["ts"].dt.floor("D")
    today_utc = pd.Timestamp.now(tz="UTC").floor("D")
    daily = (
        df.dropna(subset=["log_ret"])
        .groupby("day")["log_ret"]
        .agg(lambda s: math.sqrt(float(np.sum(np.square(s)))) if len(s) >= 20 else np.nan)
        .dropna()
    )
    daily = daily[daily.index < today_utc]
    if daily.empty:
        return 0.020
    return float(daily.tail(7).mean())


def fmt_usd_m(val: float) -> str:
    sign = "+" if val >= 0 else "-"
    return f"{sign}${abs(val):,.0f}M"


def render_chart(snap: dict, k48: pd.DataFrame, etf14: pd.DataFrame) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    bg = "#0b0f17"
    panel_bg = "#111827"
    grid_col = "#1f2937"
    text_col = "#e5e7eb"
    muted = "#9ca3af"
    green = "#00d084"
    red = "#ff4d4f"
    cyan = "#38bdf8"
    amber = "#f59e0b"

    fig, (ax1, ax2, ax3) = plt.subplots(
        3, 1, figsize=(12, 8.2), dpi=160,
        gridspec_kw={"height_ratios": [2.2, 1.1, 1.3], "hspace": 0.34},
        facecolor=bg,
    )
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor(panel_bg)
        ax.grid(True, color=grid_col, linestyle="--", linewidth=0.6, alpha=0.8)
        ax.tick_params(colors=muted, labelsize=9)
        for spine in ax.spines.values():
            spine.set_color("#263244")

    # Title Header
    title = (
        f"ZeroNoise BTC Quant | Live Institutional Tape ({snap['time_utc']})   "
        f"BTC: ${snap['perp_price']:,.1f} ({snap['chg_24h']:+.2f}%)"
    )
    subtitle = (
        f"US Spot ETF: {fmt_usd_m(snap['etf_1d'])} (1D) | {fmt_usd_m(snap['etf_5d'])} (5D)   •   "
        f"CB Prem: {snap['cb_prem']:+.3f}%   •   Perp/Spot: {snap['vol_ratio']:.1f}x   •   "
        f"7D Realized Vol: {snap['vol_7d']*100:.2f}% -> Size: {snap['size_pct']:.1f}% eq"
    )
    fig.text(0.05, 0.955, title, color=text_col, fontsize=12.5, fontweight="bold")
    fig.text(0.05, 0.922, subtitle, color=cyan, fontsize=9.5)

    # Panel 1: 48h Price + 1-sigma bounds
    ax1.plot(k48["ts"], k48["close"], color=cyan, linewidth=2.0, label="BTCUSDT 1H Close")
    p = snap["perp_price"]
    hi = p + snap["sigma_usd"]
    lo = p - snap["sigma_usd"]
    ax1.axhspan(lo, hi, color=amber, alpha=0.08, label=f"1-Sigma Band (${lo:,.0f} - ${hi:,.0f})")
    ax1.axhline(hi, color=amber, linestyle=":", linewidth=1.0, alpha=0.85)
    ax1.axhline(lo, color=amber, linestyle=":", linewidth=1.0, alpha=0.85)
    ax1.axhline(p, color="#ffffff", linestyle="--", linewidth=0.9, alpha=0.6)
    ax1.set_title("1. BTCUSDT 48H Price Action & Dynamic 1-Sigma Volatility Guardrail", color=text_col, loc="left", fontsize=10, pad=6)
    ax1.yaxis.set_major_formatter(lambda x, _: f"${x:,.0f}")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
    ax1.legend(loc="upper left", facecolor=bg, edgecolor="#263244", labelcolor=text_col, fontsize=8.5)

    # Panel 2: 48h 1h Taker Volume Delta
    d_colors = [green if v >= 0 else red for v in k48["delta"]]
    ax2.bar(k48["ts"], k48["delta"], width=0.03, color=d_colors, alpha=0.9)
    ax2.axhline(0, color=muted, linewidth=0.8)
    ax2.set_title(
        f"2. Hourly Taker Volume Delta (BTC) — Latest Closed 1H: {snap['delta_1h']:+,.0f} BTC",
        color=text_col, loc="left", fontsize=10, pad=6,
    )
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))

    # Panel 3: Last 14 Sessions US Spot Bitcoin ETF Daily Net Flows
    if not etf14.empty:
        x_idx = np.arange(len(etf14))
        e_colors = [green if v >= 0 else red for v in etf14["etf_usd_m"]]
        ax3.bar(x_idx, etf14["etf_usd_m"], color=e_colors, width=0.62, alpha=0.9)
        ax3.axhline(0, color=muted, linewidth=0.8)
        ax3.set_xticks(x_idx)
        ax3.set_xticklabels([d.strftime("%m-%d") for d in etf14["day"]], rotation=0, fontsize=8.5)
        ax3.yaxis.set_major_formatter(lambda x, _: f"${x:,.0f}M")
        ax3.set_title(
            f"3. US Spot Bitcoin ETF Daily Net Flows (Last {len(etf14)} Sessions — Bitbo) | 5D Net: {fmt_usd_m(snap['etf_5d'])}",
            color=text_col, loc="left", fontsize=10, pad=6,
        )

    fig.text(
        0.05, 0.015,
        "Live 4x/day Alerts & TimesFM 2.5 Desk: t.me/ZeroNoiseBTC   |   Free Starter & Full Repo on GitHub / Gumroad   |   [SIM] Research Only, NFA",
        color=muted, fontsize=8.5,
    )
    fig.subplots_adjust(left=0.075, right=0.97, top=0.885, bottom=0.075)
    fig.savefig(CHART_PATH, facecolor=bg)
    plt.close(fig)
    print(f"[Chart] Rendered {CHART_PATH} ({CHART_PATH.stat().st_size:,} bytes)")


def update_readme(snap: dict) -> None:
    content = README_PATH.read_text(encoding="utf-8")
    p = snap["perp_price"]
    hi = p + snap["sigma_usd"]
    lo = p - snap["sigma_usd"]
    trap = "ACTIVE (`>10x` + `CB < -0.10%`)" if (snap["vol_ratio"] > 10.0 and snap["cb_prem"] < -0.10) else "Watching"

    block = "\n".join([
        "<!-- LIVE_TAPE_START -->",
        f"*Last auto-updated via GitHub Actions: **`{snap['time_utc']}`** (Sources: {snap['perp_source']}, {snap['spot_source']}, Coinbase Exchange, Bitbo US Spot ETFs)*",
        "",
        "| Institutional Metric | Live Reading | Desk Interpretation |",
        "| :--- | :---: | :--- |",
        f"| **BTCUSDT Price** | **`${p:,.1f}`** (`{snap['chg_24h']:+.2f}%` 24h) | Live perpetual tape |",
        f"| **US Spot BTC ETF (`{snap['etf_day']}`)** | **`{fmt_usd_m(snap['etf_1d'])}`** (1D) \\| **`{fmt_usd_m(snap['etf_5d'])}`** (5D) | {'Institutional outflow regime' if snap['etf_5d'] < 0 else 'Institutional inflow bid'} |",
        f"| **Coinbase Spot Premium** | **`{snap['cb_prem']:+.3f}%`** | {'US spot selling discount' if snap['cb_prem'] < -0.05 else ('Soft US spot bid' if snap['cb_prem'] < 0 else 'Positive US spot bid')} |",
        f"| **Perp / Spot 24h Volume Ratio** | **`{snap['vol_ratio']:.1f}x`** | Rule #5 Derivatives Trap: {trap} |",
        f"| **Open Interest & 8h Funding** | **`{snap['oi_btc']/1000.0:.1f}k BTC`** \\| **`{snap['funding_pct']:+.4f}%`** | Latest closed 1H Delta: `{snap['delta_1h']:+,.0f} BTC` |",
        f"| **7D Realized Vol & Target Sizing** | **`{snap['vol_7d']*100:.2f}%`** (`±${snap['sigma_usd']:,.0f}`) | 1-Sigma: `${lo:,.0f}`–`${hi:,.0f}` \\| Size: **`{snap['size_pct']:.1f}%` eq** (`0.5% / vol`, cap `1x`) |",
        "<!-- LIVE_TAPE_END -->",
    ])

    updated, count = re.subn(
        r"<!-- LIVE_TAPE_START -->.*?<!-- LIVE_TAPE_END -->",
        block,
        content,
        flags=re.S,
    )
    if count != 1:
        raise RuntimeError("Could not locate unique LIVE_TAPE markers in README.md")
    README_PATH.write_text(updated, encoding="utf-8")
    print(f"[README] Updated live institutional tape table ({snap['time_utc']})")


def main() -> None:
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    spot_24h, spot_k1h, spot_source = fetch_spot_and_klines()
    spot_p = float(spot_24h["lastPrice"])
    spot_qvol = float(spot_24h["quoteVolume"])

    perp, perp_k1h = fetch_perp_metrics(spot_p, spot_qvol, spot_k1h)
    cb_p = fetch_coinbase_price()
    cb_prem = (cb_p - spot_p) / spot_p * 100.0

    etf_df = fetch_etf_flows(perp["perp_price"])
    if not etf_df.empty:
        etf_day = etf_df.iloc[-1]["day"].strftime("%Y-%m-%d")
        etf_1d = float(etf_df.iloc[-1]["etf_usd_m"])
        etf_5d = float(etf_df.tail(5)["etf_usd_m"].sum())
    else:
        etf_day, etf_1d, etf_5d = "N/A", 0.0, 0.0

    vol_7d = compute_7d_realized_vol(perp_k1h)
    size_pct = min(100.0, (0.005 / max(vol_7d, 1e-6)) * 100.0)
    sigma_usd = perp["perp_price"] * vol_7d

    snap = {
        "time_utc": now_utc.strftime("%Y-%m-%d %H:%M UTC"),
        "perp_price": perp["perp_price"],
        "chg_24h": perp["chg_24h"],
        "vol_ratio": perp["vol_ratio"],
        "funding_pct": perp["funding_pct"],
        "oi_btc": perp["oi_btc"],
        "perp_source": perp["perp_source"],
        "spot_source": spot_source,
        "cb_prem": cb_prem,
        "delta_1h": float(perp_k1h.iloc[-2]["delta"]) if len(perp_k1h) >= 2 else 0.0,
        "etf_day": etf_day,
        "etf_1d": etf_1d,
        "etf_5d": etf_5d,
        "vol_7d": vol_7d,
        "size_pct": size_pct,
        "sigma_usd": sigma_usd,
    }

    render_chart(snap, perp_k1h.tail(48).reset_index(drop=True), etf_df.tail(14).reset_index(drop=True))
    update_readme(snap)


if __name__ == "__main__":
    main()
