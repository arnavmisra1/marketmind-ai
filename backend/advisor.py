import math
import time

import pandas as pd
import yfinance as yf

from indicators import r

# Risk tolerance -> how much of the budget to risk per trade, the maximum
# share of the budget in a single stock, and the highest risk score allowed.
RISK_PROFILES = {
    "low": {"risk_pct": 0.005, "max_weight": 0.15, "max_risk_score": 6},
    "medium": {"risk_pct": 0.01, "max_weight": 0.20, "max_risk_score": 8},
    "high": {"risk_pct": 0.02, "max_weight": 0.30, "max_risk_score": 10},
}

BUY_THRESHOLD = 0.35
SELL_THRESHOLD = -0.35

_atr_cache = {}


def clip(x, lo=-1.0, hi=1.0):
    return max(lo, min(hi, x))


def get_atr(symbol: str, period: int = 14):
    """Average true range: how far the stock typically moves in a day."""
    entry = _atr_cache.get(symbol)
    if entry and time.time() - entry["time"] < 300:
        return entry["value"]

    df = yf.Ticker(f"{symbol}.NS").history(period="6mo").dropna()
    if len(df) < period + 1:
        return None

    prev_close = df["Close"].shift(1)
    true_range = pd.concat(
        [
            df["High"] - df["Low"],
            (df["High"] - prev_close).abs(),
            (df["Low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    value = float(true_range.rolling(period).mean().iloc[-1])

    _atr_cache[symbol] = {"value": value, "time": time.time()}
    return value


def get_advice(symbol, analysis, sentiment, prediction, budget, risk):
    profile = RISK_PROFILES[risk]
    close = analysis["close"]
    rsi = analysis["rsi"]
    risk_score = analysis["risk_score"]
    support = analysis["support"]
    resistance = analysis["resistance"]

    atr = get_atr(symbol)
    if atr is None or atr <= 0:
        atr = close * 0.02  # fallback: assume a 2% typical daily move

    # ---- 1. Turn each signal into a score between -1 and +1 ----------------
    tech_score = analysis["score"] / 4

    sent_score = None
    if sentiment and sentiment.get("score") is not None:
        sent_score = sentiment["score"]

    pred_score, best_model = None, None
    if prediction:
        reliable = [m for m in prediction["models"] if m["significant"]]
        if reliable:
            best_model = max(reliable, key=lambda m: m["edge"])
            pred_score = clip((best_model["prob_up"] - 50) / 10)

    # ---- 2. Weights ----------------------------------------------------------
    if sent_score is None:
        w_tech, w_sent = 1.0, 0.0
    else:
        w_tech, w_sent = 0.65, 0.35
    w_pred = 0.0
    if pred_score is not None:
        w_pred = 0.15
        w_tech *= 0.85
        w_sent *= 0.85

    composite = (
        w_tech * tech_score
        + w_sent * (sent_score or 0)
        + w_pred * (pred_score or 0)
    )

    # ---- 3. Rating, with safety rules ---------------------------------------
    if composite >= BUY_THRESHOLD:
        rec = "BUY"
    elif composite <= SELL_THRESHOLD:
        rec = "SELL"
    else:
        rec = "HOLD"

    rule_notes = []
    if rec == "BUY" and rsi is not None and rsi > 75:
        rec = "HOLD"
        rule_notes.append(
            "Downgraded from BUY to HOLD: RSI is above 75, so the stock is "
            "already stretched and buying into that is often poor timing."
        )
    if rec == "BUY" and risk_score > profile["max_risk_score"]:
        rec = "HOLD"
        rule_notes.append(
            f"Downgraded from BUY to HOLD: the risk score of {risk_score}/10 is "
            f"above what a '{risk}' risk tolerance allows "
            f"({profile['max_risk_score']}/10)."
        )

    agree = (
        sent_score is not None
        and abs(sent_score) >= 0.2
        and tech_score != 0
        and (tech_score > 0) == (sent_score > 0)
    )
    conviction = None
    if rec in ("BUY", "SELL"):
        conviction = "High" if abs(composite) >= 0.6 and agree else "Medium"

    # ---- 4. Price levels (volatility based) ---------------------------------
    risk_per_share = 2 * atr
    stop_loss = close - risk_per_share
    target = close + 2 * risk_per_share
    levels = {
        "entry_low": r(close - 0.5 * atr),
        "entry_high": r(close),
        "stop_loss": r(stop_loss),
        "target": r(target),
        "support": support,
        "resistance": resistance,
        "atr": r(atr),
        "risk_per_share": r(risk_per_share),
        "reward_risk": 2.0,
    }

    # ---- 5. Position sizing (BUY only) --------------------------------------
    position = None
    if rec == "BUY":
        risk_amount = budget * profile["risk_pct"]
        qty_by_risk = math.floor(risk_amount / risk_per_share)
        qty_by_cap = math.floor(budget * profile["max_weight"] / close)
        qty = max(0, min(qty_by_risk, qty_by_cap))
        position = {
            "quantity": qty,
            "amount": r(qty * close),
            "pct_of_budget": r(qty * close / budget * 100),
            "max_loss": r(qty * risk_per_share),
            "max_loss_pct": r(qty * risk_per_share / budget * 100),
            "limited_by": (
                "the risk-per-trade limit"
                if qty_by_risk <= qty_by_cap
                else "the single-stock concentration cap"
            ),
            "risk_pct": profile["risk_pct"] * 100,
            "max_weight_pct": profile["max_weight"] * 100,
            "note": (
                "Your budget is too small to buy even one share within these limits."
                if qty == 0
                else ""
            ),
        }

    # ---- 6. Signals table ---------------------------------------------------
    signals = [
        {
            "name": "Technical trend",
            "reading": f"{analysis['trend']} (vote {analysis['score']:+d} of ±4)",
            "score": r(tech_score),
            "weight": r(w_tech * 100),
            "used": True,
        },
        {
            "name": "News sentiment (FinBERT)",
            "reading": (
                f"{sentiment['label']}" if sent_score is not None else "Unavailable"
            ),
            "score": r(sent_score) if sent_score is not None else None,
            "weight": r(w_sent * 100),
            "used": sent_score is not None,
        },
        {
            "name": "Next-day prediction model",
            "reading": (
                f"{best_model['name']}: {best_model['prob_up']}% chance of up day"
                if best_model
                else "No reliable edge in backtest"
            ),
            "score": r(pred_score) if pred_score is not None else None,
            "weight": r(w_pred * 100),
            "used": pred_score is not None,
        },
    ]

    # ---- 7. Reasoning, tagged by what kind of statement it is --------------
    reasoning = []
    for reason in analysis["reasons"]:
        reasoning.append({"type": "fact", "text": reason})
    reasoning.append({
        "type": "fact",
        "text": (
            f"Annualised volatility is {analysis['volatility_pct']}% "
            f"(risk score {risk_score}/10). The 60-day range is "
            f"{support} to {resistance}."
        ),
    })
    if sent_score is not None:
        c = sentiment["counts"]
        reasoning.append({
            "type": "model",
            "text": (
                f"FinBERT scored {len(sentiment['headlines'])} recent headlines: "
                f"{c['positive']} positive, {c['neutral']} neutral, "
                f"{c['negative']} negative (overall {sentiment['score']:+}, "
                f"{sentiment['label']})."
            ),
        })
    if best_model:
        reasoning.append({
            "type": "model",
            "text": (
                f"{best_model['name']} beat the best constant guess by "
                f"{best_model['edge']:+} points in the backtest, a statistically "
                f"meaningful edge, and puts tomorrow's chance of an up day at "
                f"{best_model['prob_up']}%."
            ),
        })
    elif prediction:
        reasoning.append({
            "type": "model",
            "text": (
                "The next-day prediction models showed no reliable edge over "
                "guessing in their backtest, so they are not used in the score."
            ),
        })
    for note in rule_notes:
        reasoning.append({"type": "rule", "text": note})

    reasoning.append({
        "type": "assumption",
        "text": (
            "Signals are combined with fixed weights (technical 65%, sentiment "
            "35%, prediction 15% only when reliable). These weights are "
            "judgement calls, not fitted values."
        ),
    })
    reasoning.append({
        "type": "assumption",
        "text": (
            "The stop-loss is set 2 ATR below the price and the target at 2x the "
            "risk. Real prices can gap through a stop, and brokerage, taxes and "
            "slippage are not included."
        ),
    })

    # ---- 8. Risks -----------------------------------------------------------
    risks = []
    if risk_score >= 7:
        risks.append(
            f"High volatility ({analysis['volatility_pct']}% annualised). "
            "Expect large swings."
        )
    if rsi is not None and rsi > 70:
        risks.append("RSI is overbought, so a pullback is more likely.")
    if sent_score is None:
        risks.append("News sentiment could not be loaded, so the rating uses price signals only.")
    else:
        if sent_score <= -0.2:
            risks.append("Recent news sentiment is negative.")
        if len(sentiment["headlines"]) < 5:
            risks.append("Few recent headlines were found, so the sentiment reading is thin.")
    if resistance and close > 0 and 0 <= (resistance - close) / close < 0.02:
        risks.append("Price is within 2% of its 60-day high, where selling pressure is common.")
    if best_model is None:
        risks.append("There is no statistical support for short-term timing from the prediction models.")

    # ---- 9. What would change the view --------------------------------------
    if rec == "BUY":
        changes = [
            f"A daily close below {levels['stop_loss']} (the stop level).",
            "The 20-day average crossing below the 50-day average.",
            "News sentiment turning Bearish.",
        ]
    elif rec == "SELL":
        changes = [
            "Price moving back above its 50-day average.",
            "MACD crossing above its signal line.",
            "News sentiment turning Bullish.",
        ]
    else:
        changes = [
            "More bullish: price above its 50-day average, MACD above its signal line and news sentiment turning Bullish.",
            f"More bearish: a daily close below {levels['stop_loss']} or sentiment turning Bearish.",
        ]

    return {
        "symbol": symbol,
        "close": close,
        "recommendation": rec,
        "conviction": conviction,
        "composite_score": r(composite),
        "signals": signals,
        "reasoning": reasoning,
        "risks": risks,
        "levels": levels,
        "position": position,
        "changes": changes,
        "inputs": {"budget": budget, "risk": risk},
    }