import { useState } from "react";

const API = "http://127.0.0.1:8000";
const money = (v) =>
  v === null || v === undefined
    ? "–"
    : `₹${Number(v).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

export default function AllocatorPanel({ onSelect }) {
  const [budget, setBudget] = useState("100000");
  const [risk, setRisk] = useState("medium");
  const [symbols, setSymbols] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  function run() {
    setLoading(true);
    setError(null);
    fetch(
      `${API}/api/allocate?budget=${Number(budget) || 0}&risk=${risk}&symbols=${encodeURIComponent(symbols)}`
    )
      .then((r) => {
        if (!r.ok) throw new Error("failed");
        return r.json();
      })
      .then(setData)
      .catch(() => {
        setData(null);
        setError(
          "Could not build the allocation. The budget must be at least ₹10,000 and the backend must be running."
        );
      })
      .finally(() => setLoading(false));
  }

  return (
    <section className="panel allocator">
      <h2>Budget allocation</h2>
      <div className="warning">
        An illustration of diversification rules (caps, sector limits, a cash
        reserve) applied to the scanner's technical picks. Not personalised
        investment advice.
      </div>

      <div className="advisor-form">
        <label>
          Budget (₹)
          <input
            type="number"
            min="10000"
            value={budget}
            onChange={(e) => setBudget(e.target.value)}
          />
        </label>
        <label>
          Risk tolerance
          <select value={risk} onChange={(e) => setRisk(e.target.value)}>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>
        <label>
          Only these stocks (optional)
          <input
            type="text"
            placeholder="e.g. INFY, TCS, HDFCBANK"
            value={symbols}
            onChange={(e) => setSymbols(e.target.value)}
            style={{ width: 240 }}
          />
        </label>
        <button className="run-btn" onClick={run} disabled={loading}>
          {loading ? "Building..." : "Build allocation"}
        </button>
      </div>

      {loading && <div className="sub">Choosing stocks and measuring diversification...</div>}
      {error && <div className="error">{error}</div>}

      {data && !loading && (
        <>
          {data.positions.length === 0 ? (
            <div className="verdict">{data.message}</div>
          ) : (
            <>
              <div className="sub">
                {data.mode === "custom"
                  ? "Using your own list of stocks."
                  : "Using the scanner's bullish, not-overbought stocks."}{" "}
                Based on prices as of {data.as_of}.
              </div>

              <div className="stats">
                <div className="stat">
                  <div className="label">Invested</div>
                  <div className="stat-value">{money(data.invested)}</div>
                </div>
                <div className="stat">
                  <div className="label">Cash reserve</div>
                  <div className="stat-value">
                    {money(data.cash)} ({data.cash_pct}%)
                  </div>
                </div>
                <div className="stat">
                  <div className="label">Stocks</div>
                  <div className="stat-value">{data.positions.length}</div>
                  <div className="sub">
                    effectively {data.stats.effective_n} equal-sized
                  </div>
                </div>
                <div className="stat">
                  <div className="label">Avg risk score</div>
                  <div className="stat-value">{data.stats.avg_risk_score}/10</div>
                </div>
              </div>

              <h3>Positions</h3>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Stock</th>
                      <th>Shares</th>
                      <th>Amount</th>
                      <th>Weight</th>
                      <th>Risk</th>
                      <th>Rough stop</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.positions.map((p) => (
                      <tr
                        key={p.symbol}
                        className="clickable"
                        onClick={() => onSelect && onSelect(p.symbol)}
                      >
                        <td>
                          <strong>{p.symbol}</strong>
                          <div className="sub">{p.sector}</div>
                        </td>
                        <td>{p.shares}</td>
                        <td>{money(p.amount)}</td>
                        <td>
                          <div className="wrow">
                            <div className="bar-wrap">
                              <div
                                className="bar"
                                style={{ width: `${Math.min(100, p.weight_pct * 3)}%` }}
                              />
                            </div>
                            <span>{p.weight_pct}%</span>
                          </div>
                        </td>
                        <td>{p.risk_score}/10</td>
                        <td className="red">-{p.stop_pct}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <h3>Sector split (share of total budget)</h3>
              <ul className="importance sector-list">
                {data.sectors.map((s) => (
                  <li key={s.sector}>
                    <span>{s.sector}</span>
                    <div className="bar-wrap">
                      <div
                        className="bar"
                        style={{ width: `${Math.min(100, s.weight_pct * 2.5)}%` }}
                      />
                    </div>
                    <span className="sub">{s.weight_pct}%</span>
                  </li>
                ))}
              </ul>

              <h3>How well diversified is it?</h3>
              <div className="stats">
                <div className="stat">
                  <div className="label">Average correlation</div>
                  <div className="stat-value">
                    {data.stats.avg_correlation === null
                      ? "–"
                      : data.stats.avg_correlation}
                  </div>
                  <div className="sub">0 = independent, 1 = move together</div>
                </div>
                <div className="stat">
                  <div className="label">Portfolio volatility</div>
                  <div className="stat-value">
                    {data.stats.portfolio_vol_pct === null
                      ? "–"
                      : `${data.stats.portfolio_vol_pct}%`}
                  </div>
                  <div className="sub">
                    vs {data.stats.standalone_vol_pct ?? "–"}% if the stocks moved
                    in lockstep
                  </div>
                </div>
                <div className="stat">
                  <div className="label">Rough loss if all stops hit</div>
                  <div className="stat-value red">
                    {money(data.stats.worst_case_loss)}
                  </div>
                  <div className="sub">
                    {data.stats.worst_case_pct}% of the budget
                  </div>
                </div>
              </div>

              <div className="sub">
                "Rough stop" is 2x the stock's typical daily move, an estimate.
                Open the stock and use the advisor for exact ATR-based levels.
                Brokerage, taxes and gaps through stops are not included.
              </div>

              {data.warnings.length > 0 && (
                <>
                  <h3>Things to notice</h3>
                  <ul className="reasons">
                    {data.warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </>
              )}
            </>
          )}

          {data.excluded.length > 0 && (
            <>
              <h3>Left out</h3>
              <ul className="reasons">
                {data.excluded.map((e, i) => (
                  <li key={i}>{e}</li>
                ))}
              </ul>
            </>
          )}

          <div className="sub disclaimer">
            Rules used: per-stock cap {data.rules.stock_cap_pct}%, per-sector cap{" "}
            {data.rules.sector_cap_pct}%, cash target {data.rules.cash_target_pct}%
            {data.rules.max_per_sector
              ? `, at most ${data.rules.max_per_sector} stocks per sector`
              : ""}
            . Weights favour less volatile stocks. Past patterns do not predict
            future results.
          </div>
        </>
      )}
    </section>
  );
}