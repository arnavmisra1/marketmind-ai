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

app = FastAPI(title="MarketMind AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CACHE_SECONDS = 60
_snapshot_cache = {"data": None, "time": 0}
_indices_cache = {"data": None, "time": 0}
_history_cache = {}
_analysis_cache = {}
_compare_cache = {}
_sentiment_cache = {}
_predict_cache = {}


def cached_snapshot():
    if _snapshot_cache["data"] is None or time.time() - _snapshot_cache["time"] > CACHE_SECONDS:
        _snapshot_cache["data"] = get_market_snapshot()
        _snapshot_cache["time"] = time.time()
    return _snapshot_cache["data"]


def cached_indices():
    if _indices_cache["data"] is None or time.time() - _indices_cache["time"] > CACHE_SECONDS:
        _indices_cache["data"] = get_indices()
        _indices_cache["time"] = time.time()
    return _indices_cache["data"]


@app.get("/")
def home():
    return {"message": "MarketMind AI is running"}


@app.get("/api/snapshot")
def snapshot():
    df = cached_snapshot()
    return df.to_dict(orient="records")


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
    symbol = symbol.upper()
    if symbol not in NIFTY_STOCKS:
        raise HTTPException(status_code=404, detail="Unknown symbol")

    key = (symbol, period)
    entry = _history_cache.get(key)
    if entry is None or time.time() - entry["time"] > 300:
        _history_cache[key] = {"data": get_history(symbol, period), "time": time.time()}
    return _history_cache[key]["data"]


@app.get("/api/analysis/{symbol}")
def analysis(symbol: str):
    symbol = symbol.upper()
    if symbol not in NIFTY_STOCKS:
        raise HTTPException(status_code=404, detail="Unknown symbol")

    entry = _analysis_cache.get(symbol)
    if entry is None or time.time() - entry["time"] > 300:
        result = get_analysis(symbol)
        if result is None:
            raise HTTPException(status_code=404, detail="Not enough data")
        _analysis_cache[symbol] = {"data": result, "time": time.time()}
    return _analysis_cache[symbol]["data"]


@app.get("/api/compare")
def compare(a: str, b: str, period: str = "6mo"):
    a, b = a.upper(), b.upper()
    if a not in NIFTY_STOCKS or b not in NIFTY_STOCKS:
        raise HTTPException(status_code=404, detail="Unknown symbol")
    if a == b:
        raise HTTPException(status_code=400, detail="Choose two different stocks")

    key = (a, b, period)
    entry = _compare_cache.get(key)
    if entry is None or time.time() - entry["time"] > 300:
        result = get_compare(a, b, period)
        if result is None:
            raise HTTPException(status_code=404, detail="Not enough data")
        _compare_cache[key] = {"data": result, "time": time.time()}
    return _compare_cache[key]["data"]


@app.get("/api/sentiment/{symbol}")
def sentiment(symbol: str):
    symbol = symbol.upper()
    if symbol not in NIFTY_STOCKS:
        raise HTTPException(status_code=404, detail="Unknown symbol")

    entry = _sentiment_cache.get(symbol)
    if entry is None or time.time() - entry["time"] > 600:
        try:
            result = get_sentiment(symbol)
        except Exception as e:
            print(f"Sentiment error for {symbol}: {e}")
            raise HTTPException(status_code=502, detail="Could not fetch or score news")
        _sentiment_cache[symbol] = {"data": result, "time": time.time()}
    return _sentiment_cache[symbol]["data"]


@app.get("/api/predict/{symbol}")
def predict(symbol: str):
    symbol = symbol.upper()
    if symbol not in NIFTY_STOCKS:
        raise HTTPException(status_code=404, detail="Unknown symbol")

    entry = _predict_cache.get(symbol)
    if entry is None or time.time() - entry["time"] > 3600:  # cache 1 hour
        try:
            result = get_prediction(symbol)
        except Exception as e:
            print(f"Prediction error for {symbol}: {e}")
            raise HTTPException(status_code=502, detail="Could not build prediction")
        if result is None:
            raise HTTPException(status_code=404, detail="Not enough data")
        _predict_cache[symbol] = {"data": result, "time": time.time()}
    return _predict_cache[symbol]["data"]