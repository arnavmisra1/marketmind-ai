import yfinance as yf
import pandas as pd

NIFTY_STOCKS = [
    "ADANIENT", "ADANIPORTS", "APOLLOHOSP", "ASIANPAINT", "AXISBANK",
    "BAJAJ-AUTO", "BAJFINANCE", "BAJAJFINSV", "BEL", "BHARTIARTL",
    "CIPLA", "COALINDIA", "DRREDDY", "EICHERMOT", "ETERNAL",
    "GRASIM", "HCLTECH", "HDFCBANK", "HDFCLIFE", "HINDALCO",
    "HINDUNILVR", "ICICIBANK", "INDUSINDBK", "INFY", "ITC",
    "JIOFIN", "JSWSTEEL", "KOTAKBANK", "LT", "M&M",
    "MARUTI", "NESTLEIND", "NTPC", "ONGC", "POWERGRID",
    "RELIANCE", "SBILIFE", "SHRIRAMFIN", "SBIN", "SUNPHARMA",
    "TCS", "TATACONSUM", "TMPV", "TATASTEEL", "TECHM",
    "TITAN", "TRENT", "ULTRACEMCO", "WIPRO",
]

SECTORS = {
    "ADANIENT": "Conglomerate", "ADANIPORTS": "Infrastructure",
    "APOLLOHOSP": "Healthcare", "ASIANPAINT": "Consumer",
    "AXISBANK": "Banking", "BAJAJ-AUTO": "Auto",
    "BAJFINANCE": "Financials", "BAJAJFINSV": "Financials",
    "BEL": "Defence", "BHARTIARTL": "Telecom",
    "CIPLA": "Pharma", "COALINDIA": "Energy",
    "DRREDDY": "Pharma", "EICHERMOT": "Auto",
    "ETERNAL": "Consumer", "GRASIM": "Materials",
    "HCLTECH": "IT", "HDFCBANK": "Banking",
    "HDFCLIFE": "Financials", "HINDALCO": "Metals",
    "HINDUNILVR": "FMCG", "ICICIBANK": "Banking",
    "INDUSINDBK": "Banking", "INFY": "IT",
    "ITC": "FMCG", "JIOFIN": "Financials",
    "JSWSTEEL": "Metals", "KOTAKBANK": "Banking",
    "LT": "Infrastructure", "M&M": "Auto",
    "MARUTI": "Auto", "NESTLEIND": "FMCG",
    "NTPC": "Power", "ONGC": "Energy",
    "POWERGRID": "Power", "RELIANCE": "Energy",
    "SBILIFE": "Financials", "SHRIRAMFIN": "Financials",
    "SBIN": "Banking", "SUNPHARMA": "Pharma",
    "TCS": "IT", "TATACONSUM": "FMCG",
    "TMPV": "Auto", "TATASTEEL": "Metals",
    "TECHM": "IT", "TITAN": "Consumer",
    "TRENT": "Consumer", "ULTRACEMCO": "Materials",
    "WIPRO": "IT",
}

INDICES = {
    "NIFTY 50": "^NSEI",
    "SENSEX": "^BSESN",
    "NASDAQ": "^IXIC",
}


def get_market_snapshot():
    tickers = [f"{s}.NS" for s in NIFTY_STOCKS]
    # 3 months of data so we can compute the 20-day average volume
    raw = yf.download(tickers, period="3mo", group_by="ticker", progress=False)

    rows = []
    for symbol in NIFTY_STOCKS:
        try:
            df = raw[f"{symbol}.NS"].dropna()
            if len(df) < 22:
                print(f"Skipping {symbol}: not enough data")
                continue
            today, prev = df.iloc[-1], df.iloc[-2]
            change_pct = (today["Close"] - prev["Close"]) / prev["Close"] * 100

            avg_vol = float(df["Volume"].iloc[-21:-1].mean())
            vol_ratio = float(today["Volume"]) / avg_vol if avg_vol > 0 else 0.0

            rows.append({
                "symbol": symbol,
                "sector": SECTORS.get(symbol, "Other"),
                "open": round(float(today["Open"]), 2),
                "close": round(float(today["Close"]), 2),
                "change_pct": round(float(change_pct), 2),
                "volume": int(today["Volume"]),
                "avg_volume": int(avg_vol),
                "volume_ratio": round(vol_ratio, 2),
            })
        except KeyError:
            print(f"Skipping {symbol}: no data")

    return pd.DataFrame(rows)


def get_gainers_losers(n=5):
    df = get_market_snapshot()
    gainers = df.sort_values("change_pct", ascending=False).head(n)
    losers = df.sort_values("change_pct").head(n)
    return gainers, losers


def get_indices():
    results = []
    for name, ticker in INDICES.items():
        try:
            df = yf.Ticker(ticker).history(period="5d").dropna()
            if len(df) < 2:
                continue
            today, prev = df.iloc[-1], df.iloc[-2]
            change = today["Close"] - prev["Close"]
            results.append({
                "name": name,
                "value": round(float(today["Close"]), 2),
                "change": round(float(change), 2),
                "change_pct": round(float(change / prev["Close"] * 100), 2),
            })
        except Exception as e:
            print(f"Skipping {name}: {e}")
    return results


def get_history(symbol: str, period: str = "3mo"):
    """Daily price history plus a 20-day simple moving average."""
    df = yf.Ticker(f"{symbol}.NS").history(period="2y").dropna()
    if df.empty:
        return []

    df["sma20"] = df["Close"].rolling(20).mean()

    days = {"1mo": 22, "3mo": 66, "6mo": 132, "1y": 252}.get(period, 66)
    df = df.tail(days)

    rows = []
    for date, r in df.iterrows():
        rows.append({
            "date": date.strftime("%Y-%m-%d"),
            "open": round(float(r["Open"]), 2),
            "high": round(float(r["High"]), 2),
            "low": round(float(r["Low"]), 2),
            "close": round(float(r["Close"]), 2),
            "volume": int(r["Volume"]),
            "sma20": None if pd.isna(r["sma20"]) else round(float(r["sma20"]), 2),
        })
    return rows


def get_summary(df, indices):
    """Rule-based daily market summary built from the snapshot and index data."""
    if df.empty:
        return {"outlook": "Unknown", "headline": "No market data available."}

    total = len(df)
    advancers = int((df["change_pct"] > 0).sum())
    decliners = int((df["change_pct"] < 0).sum())
    unchanged = total - advancers - decliners
    breadth = advancers / total

    nifty = next((i for i in indices if i["name"] == "NIFTY 50"), None)
    nifty_pct = nifty["change_pct"] if nifty else float(df["change_pct"].mean())

    # Outlook rule: needs both index direction and breadth to agree
    if nifty_pct > 0.5 and breadth > 0.6:
        outlook = "Bullish"
    elif nifty_pct < -0.5 and breadth < 0.4:
        outlook = "Bearish"
    else:
        outlook = "Neutral"

    # Sector performance (average % change of stocks in each sector)
    sector_avg = (
        df.groupby("sector")["change_pct"].mean().round(2).sort_values(ascending=False)
    )
    sectors = [
        {"sector": s, "change_pct": float(v)} for s, v in sector_avg.items()
    ]

    # Unusual activity: volume 1.5x+ the 20-day average, or a 3%+ price move
    unusual = []
    flagged = df[(df["volume_ratio"] >= 1.5) | (df["change_pct"].abs() >= 3)]
    for _, r in flagged.sort_values("volume_ratio", ascending=False).head(8).iterrows():
        reasons = []
        if r["volume_ratio"] >= 1.5:
            reasons.append(f"volume {r['volume_ratio']}x its 20-day average")
        if abs(r["change_pct"]) >= 3:
            reasons.append(f"price moved {r['change_pct']}%")
        unusual.append({
            "symbol": r["symbol"],
            "change_pct": float(r["change_pct"]),
            "volume_ratio": float(r["volume_ratio"]),
            "reason": " and ".join(reasons),
        })

    best = sectors[0] if sectors else None
    worst = sectors[-1] if sectors else None
    top = df.sort_values("change_pct", ascending=False).iloc[0]
    bottom = df.sort_values("change_pct").iloc[0]

    nifty_text = (
        f"NIFTY 50 {'rose' if nifty_pct >= 0 else 'fell'} {abs(nifty_pct)}%. "
        if nifty else ""
    )
    headline = (
        f"{nifty_text}{advancers} of {total} tracked stocks advanced and "
        f"{decliners} declined. "
        f"{best['sector']} led ({best['change_pct']:+}%) while "
        f"{worst['sector']} lagged ({worst['change_pct']:+}%). "
        f"Top gainer: {top['symbol']} ({top['change_pct']:+}%). "
        f"Top loser: {bottom['symbol']} ({bottom['change_pct']:+}%)."
    )

    return {
        "outlook": outlook,
        "headline": headline,
        "breadth": {
            "advancers": advancers,
            "decliners": decliners,
            "unchanged": unchanged,
        },
        "sectors": sectors,
        "unusual": unusual,
    }


if __name__ == "__main__":
    gainers, losers = get_gainers_losers()
    print("TOP GAINERS\n", gainers.to_string(index=False))
    print("\nTOP LOSERS\n", losers.to_string(index=False))
    print("\nINDICES")
    for item in get_indices():
        print(item)