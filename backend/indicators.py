import numpy as np
import pandas as pd
import yfinance as yf


def r(x):
    """Round a value, turning NaN into None so it becomes null in JSON."""
    return None if pd.isna(x) else round(float(x), 2)


def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    close = df["Close"]

    # Moving averages
    df["sma20"] = close.rolling(20).mean()
    df["sma50"] = close.rolling(50).mean()

    # RSI (14-day, Wilder's smoothing)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss
    df["rsi"] = 100 - (100 / (1 + rs))

    # MACD (12, 26, 9)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    # Bollinger Bands (20-day, 2 standard deviations)
    std20 = close.rolling(20).std()
    df["bb_upper"] = df["sma20"] + 2 * std20
    df["bb_lower"] = df["sma20"] - 2 * std20

    return df


def get_analysis(symbol: str):
    df = yf.Ticker(f"{symbol}.NS").history(period="1y").dropna()
    if len(df) < 60:
        return None

    df = compute_indicators(df)
    last = df.iloc[-1]
    close = float(last["Close"])

    # Annualised volatility from the last 30 daily returns
    returns = df["Close"].pct_change().dropna()
    recent = returns.tail(60)
    mad = (recent - recent.median()).abs().median()
    volatility = float(1.4826 * mad * np.sqrt(252) * 100)
    risk_score = int(min(10, max(1, round(volatility / 4))))

    # Simple support / resistance: lowest low and highest high of last 60 days
    support = float(df["Low"].tail(60).min())
    resistance = float(df["High"].tail(60).max())

    # Rule-based signal: each rule votes +1 (bullish) or -1 (bearish)
    score = 0
    reasons = []

    rsi = last["rsi"]
    if pd.notna(rsi):
        if rsi < 30:
            score += 1
            reasons.append(f"RSI is {rsi:.0f}, in oversold territory (possible bounce).")
        elif rsi > 70:
            score -= 1
            reasons.append(f"RSI is {rsi:.0f}, in overbought territory (possible pullback).")
        else:
            reasons.append(f"RSI is {rsi:.0f}, in the neutral zone.")

    if pd.notna(last["sma50"]):
        if close > last["sma50"]:
            score += 1
            reasons.append("Price is above its 50-day average (medium-term uptrend).")
        else:
            score -= 1
            reasons.append("Price is below its 50-day average (medium-term downtrend).")

        if last["sma20"] > last["sma50"]:
            score += 1
            reasons.append("20-day average is above the 50-day average (positive momentum).")
        else:
            score -= 1
            reasons.append("20-day average is below the 50-day average (negative momentum).")

    if last["macd"] > last["macd_signal"]:
        score += 1
        reasons.append("MACD is above its signal line (bullish crossover state).")
    else:
        score -= 1
        reasons.append("MACD is below its signal line (bearish crossover state).")

    if score >= 2:
        trend = "Bullish"
    elif score <= -2:
        trend = "Bearish"
    else:
        trend = "Neutral"

    # Data for the charts: last 90 trading days
    tail = df.tail(90)
    series = []
    for date, row in tail.iterrows():
        series.append({
            "date": date.strftime("%Y-%m-%d"),
            "close": r(row["Close"]),
            "sma20": r(row["sma20"]),
            "sma50": r(row["sma50"]),
            "rsi": r(row["rsi"]),
            "macd": r(row["macd"]),
            "macd_signal": r(row["macd_signal"]),
            "macd_hist": r(row["macd_hist"]),
            "bb_upper": r(row["bb_upper"]),
            "bb_lower": r(row["bb_lower"]),
        })

    return {
        "symbol": symbol,
        "close": r(close),
        "trend": trend,
        "score": score,
        "reasons": reasons,
        "rsi": r(rsi),
        "volatility_pct": r(volatility),
        "risk_score": risk_score,
        "support": r(support),
        "resistance": r(resistance),
        "series": series,
    }