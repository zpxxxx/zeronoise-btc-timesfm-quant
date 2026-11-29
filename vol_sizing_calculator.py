"""
ZeroNoise BTC Quant — Volatility-Targeted Position Sizing Calculator (Free Starter)

Formula:
    size_fraction = min(max_leverage, risk_per_trade / forecast_vol)

Example:
    python vol_sizing_calculator.py --price 60000 --vol 0.0174 --equity 10000 --risk 0.005
"""

import argparse


def calculate_vol_sizing(
    price: float,
    forecast_vol: float,
    equity: float = 10000.0,
    risk_pct: float = 0.005,
    max_leverage: float = 1.0,
) -> dict:
    if price <= 0 or forecast_vol <= 0 or equity <= 0 or risk_pct <= 0:
        raise ValueError("All numeric inputs must be strictly positive.")

    size_fraction = min(max_leverage, risk_pct / forecast_vol)
    notional_usd = equity * size_fraction
    qty_btc = notional_usd / price
    one_sigma_usd = price * forecast_vol

    return {
        "price": price,
        "forecast_vol_pct": forecast_vol * 100.0,
        "one_sigma_usd": one_sigma_usd,
        "band_low": price - one_sigma_usd,
        "band_high": price + one_sigma_usd,
        "size_pct": size_fraction * 100.0,
        "notional_usd": notional_usd,
        "qty_btc": qty_btc,
        "risk_usd_at_1sigma": notional_usd * forecast_vol,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="BTCUSDT Volatility-Targeted Position Sizing Calculator")
    parser.add_argument("--price", type=float, required=True, help="Current BTCUSDT price (e.g. 60000)")
    parser.add_argument("--vol", type=float, required=True, help="Forecast daily realized volatility as decimal (e.g. 0.0174 for 1.74%%)")
    parser.add_argument("--equity", type=float, default=10000.0, help="Account equity in USD (default: 10000)")
    parser.add_argument("--risk", type=float, default=0.005, help="Risk per 1-sigma move as decimal (default: 0.005 = 0.5%%)")
    parser.add_argument("--max-lev", type=float, default=1.0, help="Maximum leverage cap (default: 1.0x)")
    args = parser.parse_args()

    r = calculate_vol_sizing(args.price, args.vol, args.equity, args.risk, args.max_lev)

    print("=== ZeroNoise BTC Quant — Volatility Sizing ([SIM]) ===")
    print(f"BTCUSDT Price       : ${r['price']:,.2f}")
    print(f"Forecast Daily Vol  : {r['forecast_vol_pct']:.2f}% (1-sigma = +/- ${r['one_sigma_usd']:,.0f})")
    print(f"Expected 1-Sigma    : ${r['band_low']:,.0f}  <-->  ${r['band_high']:,.0f}")
    print(f"Target Size         : {r['size_pct']:.1f}% of equity (cap {args.max_lev:.1f}x)")
    print(f"Position Notional   : ${r['notional_usd']:,.2f} ({r['qty_btc']:.5f} BTC)")
    print(f"1-Sigma Risk Impact : ${r['risk_usd_at_1sigma']:,.2f} ({(r['risk_usd_at_1sigma']/args.equity)*100:.2f}% equity)")


if __name__ == "__main__":
    main()
