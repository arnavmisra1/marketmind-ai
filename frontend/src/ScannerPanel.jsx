import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

const toneOf = (t) =>
  t === "Bullish" ? "bullish" : t === "Bearish" ? "bearish" : "neutral";

export default function ScannerPanel({ onSelect }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Custom scanner filters
  const [trend, setTrend] = useState("Any");
  const [maxRisk, setMaxRisk] = useState(10);
  const [rsiMin, setRsiMin] = useState(0);
  const [rsiMax, setRsiMax] = useState(100);

  function load() {
    setLoading(true);
    setError(null);
    fetch(`${API}/api/scan`)
      .then((r) => {
        if (!r.ok) throw new Error("failed");
        return r.json();
      })
      .then(setData)
      .catch(() => setError("Could not run the market scan."))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  const matches = data
    ? data.all.filter(
        (s) =>
          (trend === "Any" || s.trend === trend) &&
          s.risk_score <= Number(maxRisk) &&
          s.rsi !== null &&
          s.rsi >= Number(rsiMin) &&
          s.rsi <= Number(rsiMax)
      )
    : [];

  return (
    <section className="panel scanner">
      <div className="summary-top">
        <h2>Market scanner</h2>
        <button className="run-btn" onClick={load} disabled={loading}>
          {loading ? "Scanning..." : "Rescan"}
        </button>
      </div>

      {loading && !data && (
        <div className="sub">Scanning all NIFTY 50 stocks...</div>
      )}
      {error && <div className="error">{error}</div>}

      {data && (
        <>
          <div className="sub">
            {data.scanned} stocks scanned as of {data.as_of}:{" "}
            <span className="green">{data.distribution.Bullish} bullish</span>,{" "}
            {data.distribution.Neutral} neutral,{" "}
            <span className="red">{data.distribution.Bearish} bearish</span>{" "}
            (technical trend only)
          </div>

          <div className="scan-grid">
            <div>
              <h3>Stocks worth researching</h3>
              <div className="sub">
                Bullish technical trend and not overbought. Click one to open
                its charts and run the advisor.
              </div>
              {data.picks.length === 0 ? (
                <div className="sub">No stock meets the criteria today.</div>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>Stock</th>
                      <th>Risk</th>
                      <th>Why</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.picks.map((p) => (
                      <tr
                        key={p.symbol}
                        className="clickable"
                        onClick={() => onSelect(p.symbol)}
                      >
                        <td>
                          <strong>{p.symbol}</strong>
                          <div className="sub">{p.sector}</div>
                        </td>
                        <td>{p.risk_score}/10</td>
                        <td className="sub">{p.tags.join(" · ")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>

            <div>
              <h3>Risk alerts</h3>
              <div className="sub">
                Stocks showing warning signs. Not the same as "sell".
              </div>
              {data.alerts.length === 0 ? (
                <div className="sub">No alerts today.</div>
              ) : (
                <ul className="alerts">
                  {data.alerts.map((a) => (
                    <li
                      key={a.symbol}
                      className="clickable"
                      onClick={() => onSelect(a.symbol)}
                    >
                      <strong>{a.symbol}</strong>{" "}
                      <span className={`badge small ${toneOf(a.trend)}`}>
                        {a.trend}
                      </span>
                      <div className="sub">{a.alerts.join("; ")}</div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <h3>Custom scanner</h3>
          <div className="advisor-form">
            <label>
              Trend
              <select value={trend} onChange={(e) => setTrend(e.target.value)}>
                <option>Any</option>
                <option>Bullish</option>
                <option>Neutral</option>
                <option>Bearish</option>
              </select>
            </label>
            <label>
              Max risk score
              <input
                type="number"
                min="1"
                max="10"
                value={maxRisk}
                onChange={(e) => setMaxRisk(e.target.value)}
              />
            </label>
            <label>
              RSI from
              <input
                type="number"
                min="0"
                max="100"
                value={rsiMin}
                onChange={(e) => setRsiMin(e.target.value)}
              />
            </label>
            <label>
              RSI to
              <input
                type="number"
                min="0"
                max="100"
                value={rsiMax}
                onChange={(e) => setRsiMax(e.target.value)}
              />
            </label>
          </div>
          <div className="sub">{matches.length} stocks match</div>

          {matches.length > 0 && (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Stock</th>
                    <th>Sector</th>
                    <th>Close</th>
                    <th>Today</th>
                    <th>Trend</th>
                    <th>RSI</th>
                    <th>Risk</th>
                  </tr>
                </thead>
                <tbody>
                  {matches.map((s) => (
                    <tr
                      key={s.symbol}
                      className="clickable"
                      onClick={() => onSelect(s.symbol)}
                    >
                      <td>{s.symbol}</td>
                      <td>{s.sector}</td>
                      <td>{s.close}</td>
                      <td className={s.change_pct >= 0 ? "green" : "red"}>
                        {s.change_pct >= 0 ? "+" : ""}
                        {s.change_pct}%
                      </td>
                      <td>
                        <span className={`badge small ${toneOf(s.trend)}`}>
                          {s.trend}
                        </span>
                      </td>
                      <td>{s.rsi}</td>
                      <td>{s.risk_score}/10</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="sub disclaimer">
            Technical signals only (no news or model signals). A starting point
            for research, not a list of recommendations. Not investment advice.
          </div>
        </>
      )}
    </section>
  );
}