import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from indicators import compute_indicators, r

TRADE_COST = 0.001   # 0.1% per position change (assumed brokerage + taxes + slippage)
MIN_TRAIN = 500      # about 2 years of trading days before the first prediction
STEP = 20            # retrain every 20 trading days

FEATURE_LABELS = {
    "ret_0": "Today's return",
    "ret_1": "Return 1 day ago",
    "ret_2": "Return 2 days ago",
    "ret_5": "5-day return",
    "ret_10": "10-day return",
    "ret_20": "20-day return",
    "rsi": "RSI",
    "macd_hist": "MACD histogram",
    "dist_sma20": "Distance from 20-day avg",
    "dist_sma50": "Distance from 50-day avg",
    "vol_20": "20-day volatility",
    "vol_ratio": "Volume vs 20-day avg",
}


def make_logreg():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


def make_forest():
    return RandomForestClassifier(
        n_estimators=200,
        max_depth=5,
        min_samples_leaf=20,
        random_state=42,
        n_jobs=-1,
    )


MODELS = {
    "Logistic Regression": make_logreg,
    "Random Forest": make_forest,
}


def build_features(df: pd.DataFrame):
    df = compute_indicators(df.copy())
    close = df["Close"]
    ret = close.pct_change()

    feats = pd.DataFrame(index=df.index)
    feats["ret_0"] = ret
    feats["ret_1"] = ret.shift(1)
    feats["ret_2"] = ret.shift(2)
    feats["ret_5"] = close.pct_change(5)
    feats["ret_10"] = close.pct_change(10)
    feats["ret_20"] = close.pct_change(20)
    feats["rsi"] = df["rsi"]
    feats["macd_hist"] = df["macd_hist"] / close
    feats["dist_sma20"] = close / df["sma20"] - 1
    feats["dist_sma50"] = close / df["sma50"] - 1
    feats["vol_20"] = ret.rolling(20).std()
    feats["vol_ratio"] = df["Volume"] / df["Volume"].rolling(20).mean()

    # What we try to predict: the return from today's close to tomorrow's close
    fwd_ret = close.shift(-1) / close - 1
    return feats, fwd_ret


def walk_forward(X, y, make_model):
    """Train on the past only, predict the next STEP days, then move forward."""
    probs = pd.Series(np.nan, index=X.index)
    for start in range(MIN_TRAIN, len(X), STEP):
        end = min(start + STEP, len(X))
        model = make_model()
        model.fit(X.iloc[:start], y.iloc[:start])
        probs.iloc[start:end] = model.predict_proba(X.iloc[start:end])[:, 1]
    return probs.dropna()


def get_prediction(symbol: str):
    df = yf.Ticker(f"{symbol}.NS").history(period="5y").dropna()
    if len(df) < MIN_TRAIN + 150:
        return None

    feats, fwd_ret = build_features(df)
    cols = list(feats.columns)

    data = feats.copy()
    data["fwd_ret"] = fwd_ret
    usable = data.dropna(subset=cols)

    latest = usable.iloc[[-1]][cols]  # today's features (tomorrow is unknown)
    labeled = usable.dropna(subset=["fwd_ret"])
    X = labeled[cols]
    y = (labeled["fwd_ret"] > 0).astype(int)
    if len(X) < MIN_TRAIN + 100:
        return None

    results = []
    equity = None
    fitted = {}

    for name, make_model in MODELS.items():
        probs = walk_forward(X, y, make_model)
        idx = probs.index
        y_test = y.loc[idx]
        fwd_test = labeled.loc[idx, "fwd_ret"]

        n = len(y_test)
        pred = (probs > 0.5).astype(int)
        accuracy = float((pred == y_test).mean())
        up_rate = float(y_test.mean())
        baseline = max(up_rate, 1 - up_rate)   # best constant guess
        edge = accuracy - baseline
        se = float(np.sqrt(baseline * (1 - baseline) / n))
        significant = bool(edge > 2 * se)

        # Simple strategy: hold the stock on days the model says "up", else cash
        changes = pred.diff().abs()
        changes.iloc[0] = pred.iloc[0]
        strat = pred * fwd_test - TRADE_COST * changes
        strat_curve = (1 + strat).cumprod() * 100

        if equity is None:
            equity = pd.DataFrame({"Buy and hold": (1 + fwd_test).cumprod() * 100})
            buyhold_return = float(equity["Buy and hold"].iloc[-1] - 100)
        equity[name] = strat_curve

        # Final model on all data, to estimate tomorrow
        final = make_model()
        final.fit(X, y)
        fitted[name] = final

        results.append({
            "name": name,
            "accuracy": r(accuracy * 100),
            "baseline": r(baseline * 100),
            "edge": r(edge * 100),
            "significant": significant,
            "prob_up": r(float(final.predict_proba(latest)[0, 1]) * 100),
            "strategy_return": r(float(strat_curve.iloc[-1] - 100)),
            "trades": int(changes.sum()),
        })

    # What the Random Forest relied on most
    forest = fitted["Random Forest"]
    imp = sorted(
        zip(cols, forest.feature_importances_), key=lambda t: t[1], reverse=True
    )[:5]
    importances = [
        {"feature": FEATURE_LABELS.get(c, c), "importance": r(float(v) * 100)}
        for c, v in imp
    ]

    # A typical one-day move, based on recent volatility (not a forecast)
    close = float(df["Close"].iloc[-1])
    daily_vol = float(df["Close"].pct_change().tail(60).std())

    if any(m["significant"] for m in results):
        verdict = (
            "At least one model beat the best constant guess by more than "
            "random chance would explain in this test. Treat that with "
            "scepticism: it is one stock, one time period, and we tested "
            "several models, so some luck is likely involved."
        )
    else:
        verdict = (
            "Neither model shows a statistically reliable edge over simply "
            "guessing the most common outcome for this stock. That is the "
            "normal result for daily price direction, which is very noisy."
        )

    equity_rows = [
        {"date": d.strftime("%Y-%m-%d"), **{k: r(v) for k, v in row.items()}}
        for d, row in equity.iterrows()
    ]

    return {
        "symbol": symbol,
        "last_close": r(close),
        "test_days": int(len(equity)),
        "test_start": equity.index[0].strftime("%d %b %Y"),
        "test_end": equity.index[-1].strftime("%d %b %Y"),
        "buyhold_return": r(buyhold_return),
        "trade_cost_pct": TRADE_COST * 100,
        "models": results,
        "verdict": verdict,
        "importances": importances,
        "typical_move": {
            "low": r(close * (1 - daily_vol)),
            "high": r(close * (1 + daily_vol)),
            "pct": r(daily_vol * 100),
        },
        "equity": equity_rows,
    }


if __name__ == "__main__":
    out = get_prediction("INFY")
    print(f"{out['symbol']}: tested {out['test_days']} days "
          f"({out['test_start']} to {out['test_end']})")
    print(f"Buy and hold return: {out['buyhold_return']}%")
    for m in out["models"]:
        print(
            f"{m['name']:20} accuracy {m['accuracy']}% | baseline {m['baseline']}% | "
            f"edge {m['edge']:+}pts | significant: {m['significant']} | "
            f"P(up tomorrow) {m['prob_up']}% | strategy {m['strategy_return']}%"
        )
    print(out["verdict"])