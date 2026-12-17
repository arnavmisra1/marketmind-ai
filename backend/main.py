import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from market import (
    get_market_snapshot,
    get_indices,
    get_history,
    get_summary,
    NIFTY_STOCKS,
)
from indicators import get_analysis
from compare import get_compare
from sentiment import get_sentiment
from predict import get_prediction
from advisor import get_advice, RISK_PROFILES
from scanner import get_scan
from allocator import allocate

app = FastAPI(title="MarketMind AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_cache = {}


def cached(key, ttl, fn, *args):
    """Return a cached result if it is fresh, otherwise compute and store it."""
    entry = _cache.get(key)
    if entry is None or time.time() - entry["time"] > ttl:
        _cache[key] = {"data": fn(*args), "time": time.time()}
    return _cache[key]["data"]


def check_symbol(symbol: str) -> str:
    symbol = symbol.upper()
    if symbol not in NIFTY_STOCKS:
        raise HTTPException(status_code=404, detail="Unknown symbol")
    return symbol


def cached_snapshot():
    return cached("snapshot", 60, get_market_snapshot)


def cached_indices():
    return cached("indices", 60, get_indices)


@app.get("/")
def home():
    return {"message": "MarketMind AI is running"}


@app.get("/api/snapshot")
def snapshot():
    return cached_snapshot().to_dict(orient="records")


@app.get("/api/movers")
def movers(n: int = 5):
    df = cached_snapshot()
    gainers = df.sort_values("change_pct", ascending=False).head(n)
    losers = df.sort_values("change_pct").head(n)
    return {
        "gainers": gainers.to_dict(orient="records"),
        "losers": losers.to_dict(orient="records"),
    }


@app.get("/api/indices")
def indices():
    return cached_indices()


@app.get("/api/summary")
def summary():
    return get_summary(cached_snapshot(), cached_indices())


@app.get("/api/history/{symbol}")
def history(symbol: str, period: str = "3mo"):
    symbol = check_symbol(symbol)
    return cached(("history", symbol, period), 300, get_history, symbol, period)


@app.get("/api/analysis/{symbol}")
def analysis(symbol: str):
    symbol = check_symbol(symbol)
    result = cached(("analysis", symbol), 300, get_analysis, symbol)
    if result is None:
        raise HTTPException(status_code=404, detail="Not enough data")
    return result


@app.get("/api/compare")
def compare(a: str, b: str, period: str = "6mo"):
    a, b = check_symbol(a), check_symbol(b)
    if a == b:
        raise HTTPException(status_code=400, detail="Choose two different stocks")
    result = cached(("compare", a, b, period), 300, get_compare, a, b, period)
    if result is None:
        raise HTTPException(status_code=404, detail="Not enough data")
    return result


@app.get("/api/sentiment/{symbol}")
def sentiment(symbol: str):
    symbol = check_symbol(symbol)
    try:
        return cached(("sentiment", symbol), 600, get_sentiment, symbol)
    except Exception as e:
        print(f"Sentiment error for {symbol}: {e}")
        raise HTTPException(status_code=502, detail="Could not fetch or score news")


@app.get("/api/predict/{symbol}")
def predict(symbol: str):
    symbol = check_symbol(symbol)
    try:
        result = cached(("predict", symbol), 3600, get_prediction, symbol)
    except Exception as e:
        print(f"Prediction error for {symbol}: {e}")
        raise HTTPException(status_code=502, detail="Could not build prediction")
    if result is None:
        raise HTTPException(status_code=404, detail="Not enough data")
    return result


@app.get("/api/advisor/{symbol}")
def advisor(symbol: str, budget: float = 100000, risk: str = "medium"):
    symbol = check_symbol(symbol)
    if risk not in RISK_PROFILES:
        raise HTTPException(status_code=400, detail="risk must be low, medium or high")
    if budget < 1000:
        raise HTTPException(status_code=400, detail="budget must be at least 1000")

    analysis_data = cached(("analysis", symbol), 300, get_analysis, symbol)
    if analysis_data is None:
        raise HTTPException(status_code=404, detail="Not enough data")

    # Sentiment and prediction are optional: if either fails, the advisor
    # still works with the signals it has.
    try:
        sentiment_data = cached(("sentiment", symbol), 600, get_sentiment, symbol)
    except Exception as e:
        print(f"Advisor: sentiment unavailable for {symbol}: {e}")
        sentiment_data = None

    try:
        prediction_data = cached(("predict", symbol), 3600, get_prediction, symbol)
    except Exception as e:
        print(f"Advisor: prediction unavailable for {symbol}: {e}")
        prediction_data = None

    return get_advice(
        symbol, analysis_data, sentiment_data, prediction_data, budget, risk
    )

@app.get("/api/scan")
def scan():
    try:
        result = cached("scan", 600, get_scan)  # cache 10 minutes
    except Exception as e:
        print(f"Scan error: {e}")
        raise HTTPException(status_code=502, detail="Could not run the scan")
    if result is None:
        raise HTTPException(status_code=404, detail="No data")
    return result

@app.get("/api/allocate")
def allocate_portfolio(budget: float = 100000, risk: str = "medium", symbols: str = ""):
    if risk not in RISK_PROFILES:
        raise HTTPException(status_code=400, detail="risk must be low, medium or high")
    if budget < 10000:
        raise HTTPException(status_code=400, detail="budget must be at least 10000")

    try:
        scan_data = cached("scan", 600, get_scan)
    except Exception as e:
        print(f"Allocator: scan failed: {e}")
        raise HTTPException(status_code=502, detail="Could not run the scan")
    if scan_data is None:
        raise HTTPException(status_code=404, detail="No data")

    custom = [s for s in symbols.split(",") if s.strip()] or None
    try:
        return allocate(scan_data, budget, risk, custom)
    except Exception as e:
        print(f"Allocator error: {e}")
        raise HTTPException(status_code=502, detail="Could not build the allocation")