import pandas as pd
import yfinance as yf

from indicators import get_analysis, r
from market import SECTORS

PERIOD_DAYS = {"1mo": 22, "3mo": 66, "6mo": 132, "1y": 252}


def _pct_return(close: pd.Series, days: int):
    """Return over the last `days` trading days, or None if not enough data."""
    if len(close) <= days:
        return None
    return (close.iloc[-1] / close.iloc[-1 - days] - 1) * 100


def get_compare(a: str, b: str, period: str = "6mo"):
    days = PERIOD_DAYS.get(period, 132)

    closes = {}
    for sym in (a, b):
        df = yf.Ticker(f"{sym}.NS").history(period="2y").dropna()
        if df.empty:
            return None
        closes[sym] = df["Close"]

    # Keep only dates where both stocks traded
    both = pd.concat([closes[a], closes[b]], axis=1, keys=["a", "b"]).dropna()
    if len(both) < days + 1:
        return None

    window = both.tail(days)
    rebased = window / window.iloc[0] * 100
    correlation = window["a"].pct_change().corr(window["b"].pct_change())

    analyses = {a: get_analysis(a), b: get_analysis(b)}
    if analyses[a] is None or analyses[b] is None:
        return None

    def metrics(sym, col):
        full = both[col]
        win = window[col]
        drawdown = (win / win.cummax() - 1).min() * 100
        an = analyses[sym]
        return {
            "symbol": sym,
            "sector": SECTORS.get(sym, "Other"),
            "close": r(win.iloc[-1]),
            "ret_1m": r(_pct_return(full, 22)),
            "ret_3m": r(_pct_return(full, 66)),
            "ret_6m": r(_pct_return(full, 132)),
            "period_return": r((win.iloc[-1] / win.iloc[0] - 1) * 100),
            "max_drawdown": r(drawdown),
            "volatility_pct": an["volatility_pct"],
            "risk_score": an["risk_score"],
            "rsi": an["rsi"],
            "trend": an["trend"],
            "trend_score": an["score"],
        }

    ma, mb = metrics(a, "a"), metrics(b, "b")

    # Plain-English comparison: who came out ahead on each measure
    edges = []

    def edge(label, va, vb, higher_is_better, fmt):
        if va is None or vb is None or va == vb:
            return
        a_wins = (va > vb) if higher_is_better else (va < vb)
        winner, loser = (a, b) if a_wins else (b, a)
        wv, lv = (va, vb) if a_wins else (vb, va)
        edges.append(f"{winner} {label} ({fmt(wv)} vs {fmt(lv)} for {loser}).")

    edge(f"returned more over {period}", ma["period_return"], mb["period_return"],
         True, lambda v: f"{v:+.1f}%")
    edge("had a shallower worst drop", ma["max_drawdown"], mb["max_drawdown"],
         True, lambda v: f"{v:.1f}%")
    edge("has lower volatility", ma["volatility_pct"], mb["volatility_pct"],
         False, lambda v: f"{v:.1f}%")
    edge("has the stronger technical trend score", ma["trend_score"], mb["trend_score"],
         True, lambda v: f"{v:+d}")

    if pd.notna(correlation):
        if correlation > 0.7:
            edges.append(
                f"Correlation is {correlation:.2f}: they tend to move together, "
                "so holding both gives limited diversification."
            )
        elif correlation < 0.3:
            edges.append(
                f"Correlation is {correlation:.2f}: they move fairly independently, "
                "which helps diversification."
            )
        else:
            edges.append(f"Correlation is {correlation:.2f}: moderate co-movement.")

    series = [
        {"date": d.strftime("%Y-%m-%d"), "a": r(row["a"]), "b": r(row["b"])}
        for d, row in rebased.iterrows()
    ]

    return {
        "period": period,
        "a": ma,
        "b": mb,
        "correlation": r(correlation),
        "edges": edges,
        "series": series,
    }