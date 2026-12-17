import math

import numpy as np
import pandas as pd
import yfinance as yf

from advisor import RISK_PROFILES
from indicators import r

# Portfolio-level rules by risk tolerance (all as fractions of the total budget)
PORTFOLIO_RULES = {
    "low": {"cash": 0.20, "max_positions": 8, "sector_cap": 0.30},
    "medium": {"cash": 0.10, "max_positions": 7, "sector_cap": 0.35},
    "high": {"cash": 0.05, "max_positions": 6, "sector_cap": 0.45},
}
MAX_PER_SECTOR = 2


def pick_candidates(rows, profile, rules, custom):
    """Choose which stocks to consider. `rows` come ranked best first."""
    excluded = []

    if custom:
        by_symbol = {a["symbol"]: a for a in rows}
        pool = []
        for sym in [s.strip().upper() for s in custom]:
            a = by_symbol.get(sym)
            if a is None:
                excluded.append(f"{sym}: not in the scanned NIFTY 50 list, or no data")
            elif a["risk_score"] > profile["max_risk_score"]:
                excluded.append(
                    f"{sym}: risk score {a['risk_score']}/10 is above the limit "
                    "for this risk tolerance"
                )
            elif all(sym != p["symbol"] for p in pool):
                pool.append(a)
        return pool[:12], excluded

    pool = [
        a for a in rows
        if a["trend"] == "Bullish"
        and a["rsi"] is not None
        and a["rsi"] <= 75
        and a["risk_score"] <= profile["max_risk_score"]
    ]
    chosen, per_sector = [], {}
    for a in pool:
        if per_sector.get(a["sector"], 0) >= MAX_PER_SECTOR:
            continue
        chosen.append(a)
        per_sector[a["sector"]] = per_sector.get(a["sector"], 0) + 1
        if len(chosen) >= rules["max_positions"]:
            break
    return chosen, excluded


def apply_caps(w, sectors, stock_cap, sector_cap):
    """Enforce per-stock and per-sector caps, passing any excess to uncapped
    stocks. Whatever cannot be placed is left over and becomes cash."""
    w = dict(w)
    capped = set()

    for _ in range(50):
        excess = 0.0

        for s in w:
            if w[s] > stock_cap + 1e-12:
                excess += w[s] - stock_cap
                w[s] = stock_cap
                capped.add(s)

        by_sector = {}
        for s in w:
            by_sector.setdefault(sectors[s], []).append(s)
        for members in by_sector.values():
            total = sum(w[m] for m in members)
            if total > sector_cap + 1e-12:
                scale = sector_cap / total
                for m in members:
                    excess += w[m] * (1 - scale)
                    w[m] *= scale
                    capped.add(m)

        if excess < 1e-9:
            break

        free = [s for s in w if s not in capped]
        if not free:
            break
        base = sum(w[s] for s in free)
        for s in free:
            share = (w[s] / base) if base > 0 else 1 / len(free)
            w[s] += excess * share

    return w


def portfolio_stats(positions, budget):
    """Correlation and volatility of the chosen stocks from 6 months of prices."""
    tickers = [f"{p['symbol']}.NS" for p in positions]
    try:
        closes = yf.download(tickers, period="6mo", progress=False)["Close"]
        if isinstance(closes, pd.Series):
            closes = closes.to_frame(tickers[0])
        cols = [t for t in tickers if t in closes.columns]
        closes = closes[cols].dropna()
        rets = closes.pct_change().dropna()
        if len(rets) < 30 or not cols:
            return None

        amounts = {f"{p['symbol']}.NS": p["amount"] for p in positions}
        w = np.array([amounts[c] / budget for c in cols])
        cov = rets.cov().values * 252
        port_vol = float(np.sqrt(w @ cov @ w)) * 100
        standalone = float((w * np.sqrt(np.diag(cov))).sum()) * 100

        n = len(cols)
        avg_corr = None
        if n >= 2:
            corr = rets.corr().values
            avg_corr = float((corr.sum() - n) / (n * (n - 1)))

        return {
            "avg_correlation": avg_corr,
            "portfolio_vol_pct": port_vol,
            "standalone_vol_pct": standalone,
        }
    except Exception as e:
        print(f"Allocator: could not compute portfolio stats: {e}")
        return None


def allocate(scan, budget, risk, custom=None):
    profile = RISK_PROFILES[risk]
    rules = PORTFOLIO_RULES[risk]

    candidates, excluded = pick_candidates(scan["all"], profile, rules, custom)
    base = {
        "budget": budget,
        "risk": risk,
        "mode": "custom" if custom else "auto",
        "as_of": scan["as_of"],
        "rules": {
            "cash_target_pct": rules["cash"] * 100,
            "stock_cap_pct": profile["max_weight"] * 100,
            "sector_cap_pct": rules["sector_cap"] * 100,
            "max_per_sector": None if custom else MAX_PER_SECTOR,
        },
        "excluded": excluded,
    }

    if not candidates:
        return {
            **base,
            "positions": [],
            "message": (
                "No stocks passed the filters today, so the whole budget would "
                "stay in cash. That is a valid outcome, not an error."
            ),
        }

    # Inverse-volatility weights with a small tilt towards stronger trends
    sectors = {a["symbol"]: a["sector"] for a in candidates}
    raw = {}
    for a in candidates:
        vol = a["volatility_pct"] or 25.0
        tilt = max(0.3, 1 + 0.15 * (a["score"] - 2))
        raw[a["symbol"]] = tilt / vol

    investable = 1 - rules["cash"]
    total = sum(raw.values())
    weights = {s: investable * v / total for s, v in raw.items()}
    weights = apply_caps(weights, sectors, profile["max_weight"], rules["sector_cap"])

    # Convert to whole shares
    positions, skipped = [], []
    for a in candidates:
        slice_amount = weights[a["symbol"]] * budget
        shares = math.floor(slice_amount / a["close"])
        if shares < 1:
            skipped.append(
                f"{a['symbol']}: one share costs {a['close']}, more than its "
                f"slice of {round(slice_amount)}"
            )
            continue
        amount = shares * a["close"]
        vol = a["volatility_pct"]
        stop_pct = max(2.0, 2 * vol / math.sqrt(252)) if vol else 4.0
        positions.append({
            "symbol": a["symbol"],
            "sector": a["sector"],
            "close": a["close"],
            "shares": shares,
            "amount": amount,
            "risk_score": a["risk_score"],
            "trend": a["trend"],
            "rsi": a["rsi"],
            "stop_pct": stop_pct,
            "loss_at_stop": amount * stop_pct / 100,
        })

    if not positions:
        return {
            **base,
            "positions": [],
            "excluded": excluded + skipped,
            "message": "The budget is too small to buy whole shares of the selected stocks.",
        }

    invested = sum(p["amount"] for p in positions)
    cash = budget - invested

    for p in positions:
        p["weight_pct"] = r(p["amount"] / budget * 100)
        p["amount"] = r(p["amount"])
        p["stop_pct"] = r(p["stop_pct"])
        p["loss_at_stop"] = r(p["loss_at_stop"])

    # Sector breakdown
    by_sector = {}
    for p in positions:
        by_sector[p["sector"]] = by_sector.get(p["sector"], 0) + p["amount"]
    sector_rows = [
        {"sector": s, "amount": r(v), "weight_pct": r(v / budget * 100)}
        for s, v in sorted(by_sector.items(), key=lambda t: t[1], reverse=True)
    ]

    shares_of_invested = [p["amount"] / invested for p in positions]
    effective_n = 1 / sum(x * x for x in shares_of_invested)
    avg_risk = sum(p["amount"] * p["risk_score"] for p in positions) / invested
    worst_case = sum(p["loss_at_stop"] for p in positions)

    stats = {
        "effective_n": r(effective_n),
        "avg_risk_score": r(avg_risk),
        "worst_case_loss": r(worst_case),
        "worst_case_pct": r(worst_case / budget * 100),
        "avg_correlation": None,
        "portfolio_vol_pct": None,
        "standalone_vol_pct": None,
    }
    extra = portfolio_stats(
        [{"symbol": p["symbol"], "amount": p["amount"]} for p in positions], budget
    )
    if extra:
        stats["avg_correlation"] = (
            r(extra["avg_correlation"]) if extra["avg_correlation"] is not None else None
        )
        stats["portfolio_vol_pct"] = r(extra["portfolio_vol_pct"])
        stats["standalone_vol_pct"] = r(extra["standalone_vol_pct"])

    # Plain-English warnings
    warnings = []
    cash_pct = cash / budget * 100
    if cash_pct > rules["cash"] * 100 + 5:
        warnings.append(
            f"{cash_pct:.0f}% of the budget is in cash (target about "
            f"{rules['cash'] * 100:.0f}%) because position caps, the number of "
            "candidates or share prices left money unallocated."
        )
    if len(positions) < 3:
        warnings.append("Fewer than 3 stocks, so diversification is limited.")
    if stats["avg_correlation"] is not None and stats["avg_correlation"] > 0.6:
        warnings.append(
            f"Average correlation is {stats['avg_correlation']}: these stocks tend "
            "to move together, so diversification is weaker than the number of "
            "stocks suggests."
        )
    if sector_rows and sector_rows[0]["weight_pct"] > 30:
        warnings.append(
            f"{sector_rows[0]['sector']} makes up {sector_rows[0]['weight_pct']}% "
            "of the budget."
        )
    if custom:
        weak = [p["symbol"] for p in positions if p["trend"] != "Bullish"]
        if weak:
            warnings.append(
                "Not currently in a bullish technical trend: " + ", ".join(weak) + "."
            )

    return {
        **base,
        "positions": positions,
        "excluded": excluded + skipped,
        "invested": r(invested),
        "cash": r(cash),
        "cash_pct": r(cash_pct),
        "sectors": sector_rows,
        "stats": stats,
        "warnings": warnings,
    }