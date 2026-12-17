import yfinance as yf

from indicators import analyse_df
from market import NIFTY_STOCKS, SECTORS


def clip(x, lo, hi):
    return max(lo, min(hi, x))


def rank_key(a):
    """Order stocks by trend score, using distance above the 50-day average to break ties."""
    return a["score"] + clip((a["dist_sma50_pct"] or 0) / 10, -0.5, 0.5)


def tags_for(a):
    tags = []
    if a["dist_sma50_pct"] is not None:
        tags.append("Above 50D avg" if a["dist_sma50_pct"] > 0 else "Below 50D avg")
    if a["sma20_above_sma50"]:
        tags.append("20D > 50D")
    if a["macd_bullish"]:
        tags.append("MACD bullish")
    if a["rsi"] is not None:
        tags.append(f"RSI {a['rsi']:.0f}")
    return tags


def alerts_for(a):
    out = []
    if a["risk_score"] >= 8:
        out.append(f"Very high volatility ({a['volatility_pct']}% annualised)")
    if a["rsi"] is not None:
        if a["rsi"] > 75:
            out.append(f"RSI overbought ({a['rsi']:.0f})")
        elif a["rsi"] < 25:
            out.append(f"RSI oversold ({a['rsi']:.0f})")
    if abs(a["change_pct"]) >= 4:
        out.append(f"Large move today ({a['change_pct']:+}%)")
    if a["volume_ratio"] is not None and a["volume_ratio"] >= 2:
        out.append(f"Volume {a['volume_ratio']}x its 20-day average")
    if a["trend"] == "Bearish" and (a["dist_sma50_pct"] or 0) < 0:
        out.append("Bearish trend, trading below its 50-day average")
    return out


def compact(a, **extra):
    return {
        "symbol": a["symbol"],
        "sector": a["sector"],
        "close": a["close"],
        "change_pct": a["change_pct"],
        "trend": a["trend"],
        "score": a["score"],
        "rsi": a["rsi"],
        "risk_score": a["risk_score"],
        "volatility_pct": a["volatility_pct"],
        **extra,
    }


def get_scan():
    tickers = [f"{s}.NS" for s in NIFTY_STOCKS]
    raw = yf.download(tickers, period="1y", group_by="ticker", progress=False)

    rows = []
    for sym in NIFTY_STOCKS:
        try:
            df = raw[f"{sym}.NS"].dropna()
        except KeyError:
            print(f"Scanner: skipping {sym}, no data")
            continue
        a = analyse_df(sym, df, include_series=False)
        if a is None:
            print(f"Scanner: skipping {sym}, not enough data")
            continue
        a["sector"] = SECTORS.get(sym, "Other")
        rows.append(a)

    if not rows:
        return None

    # Stocks worth researching: bullish trend that is not already stretched
    picks = [
        a for a in rows
        if a["trend"] == "Bullish" and a["rsi"] is not None and a["rsi"] <= 75
    ]
    picks.sort(key=rank_key, reverse=True)

    # Risk alerts: most warning signs first, then highest risk score
    flagged = [(a, alerts_for(a)) for a in rows]
    flagged = [(a, al) for a, al in flagged if al]
    flagged.sort(key=lambda t: (len(t[1]), t[0]["risk_score"]), reverse=True)

    distribution = {
        "Bullish": sum(1 for a in rows if a["trend"] == "Bullish"),
        "Neutral": sum(1 for a in rows if a["trend"] == "Neutral"),
        "Bearish": sum(1 for a in rows if a["trend"] == "Bearish"),
    }

    return {
        "as_of": rows[0]["as_of"],
        "scanned": len(rows),
        "distribution": distribution,
        "picks": [compact(a, tags=tags_for(a)) for a in picks[:10]],
        "alerts": [compact(a, alerts=al) for a, al in flagged[:10]],
        "all": [compact(a) for a in sorted(rows, key=rank_key, reverse=True)],
    }


if __name__ == "__main__":
    out = get_scan()
    print(f"Scanned {out['scanned']} stocks as of {out['as_of']}")
    print(out["distribution"])
    print("\nWORTH RESEARCHING")
    for p in out["picks"]:
        print(f"  {p['symbol']:12} score {p['score']:+d}  {', '.join(p['tags'])}")
    print("\nRISK ALERTS")
    for a in out["alerts"]:
        print(f"  {a['symbol']:12} {'; '.join(a['alerts'])}")