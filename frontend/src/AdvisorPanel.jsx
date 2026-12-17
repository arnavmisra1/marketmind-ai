import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";
const money = (v) =>
  v === null || v === undefined
    ? "–"
    : `₹${Number(v).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

const TAGS = {
  fact: "Fact",
  model: "Model",
  assumption: "Assumption",
  rule: "Rule",
};

function toneFor(rec) {
  if (rec === "BUY") return "bullish";
  if (rec === "SELL") return "bearish";
  return "neutral";
}

export default function AdvisorPanel({ symbol }) {
  const [budget, setBudget] = useState("100000");
  const [risk, setRisk] = useState("medium");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Clear the old result when a different stock is selected
  useEffect(() => {
    setData(null);
    setError(null);
  }, [symbol]);

  function run() {
    setLoading(true);
    setError(null);
    fetch(
      `${API}/api/advisor/${symbol}?budget=${Number(budget) || 0}&risk=${risk}`
    )
      .then((r) => {
        if (!r.ok) throw new Error("failed");
        return r.json();
      })
      .then(setData)
      .catch(() => {
        setData(null);
        setError(
          "Could not generate the research view. Check the budget (at least 1000) and that the backend is running."
        );
      })
      .finally(() => setLoading(false));
  }

  if (!symbol) return null;

  return (
    <div className="panel advisor">
      <div className="summary-top">
        <h2>{symbol} investment research view</h2>
        {data && (
          <span className={`badge rec-badge ${toneFor(data.recommendation)}`}>
            {data.recommendation}
            {data.conviction ? ` · ${data.conviction} conviction` : ""}
          </span>
        )}
      </div>

      <div className="warning">
        A rule-based research view built from the signals in this app, for
        learning. It is not personalised investment advice.
      </div>

      <div className="advisor-form">
        <label>
          Budget (₹)
          <input
            type="number"
            min="1000"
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
        <button className="run-btn" onClick={run} disabled={loading}>
          {loading ? "Working..." : "Generate research view"}
        </button>
      </div>

      {loading && (
        <div className="sub">
          Combining technical, sentiment and model signals. The first run can
          take up to a minute.
        </div>
      )}
      {error && <div className="error">{error}</div>}

      {data && !loading && (
        <>
          <h3>Signals combined</h3>
          <table>
            <thead>
              <tr>
                <th>Signal</th>
                <th>Reading</th>
                <th>Score</th>
                <th>Weight</th>
              </tr>
            </thead>
            <tbody>
              {data.signals.map((s) => (
                <tr key={s.name} className={s.used ? "" : "muted"}>
                  <td>{s.name}</td>
                  <td>{s.reading}</td>
                  <td>{s.score === null ? "not used" : s.score}</td>
                  <td>{s.weight}%</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="sub">
            Combined score: <strong>{data.composite_score}</strong> (BUY at
            +0.35 or above, SELL at -0.35 or below)
          </div>

          <h3>Reasoning</h3>
          <ul className="reasoning">
            {data.reasoning.map((item, i) => (
              <li key={i}>
                <span className={`tag ${item.type}`}>{TAGS[item.type]}</span>
                <span>{item.text}</span>
              </li>
            ))}
          </ul>

          <h3>
            {data.recommendation === "BUY" ? "Price levels" : "Reference levels"}
          </h3>
          <div className="stats">
            <div className="stat">
              <div className="label">Entry range</div>
              <div className="stat-value">
                {money(data.levels.entry_low)} to {money(data.levels.entry_high)}
              </div>
            </div>
            <div className="stat">
              <div className="label">Stop-loss (2 ATR)</div>
              <div className="stat-value red">{money(data.levels.stop_loss)}</div>
            </div>
            <div className="stat">
              <div className="label">Target (1:2 risk/reward)</div>
              <div className="stat-value green">{money(data.levels.target)}</div>
            </div>
            <div className="stat">
              <div className="label">Support / Resistance (60d)</div>
              <div className="stat-value">
                {money(data.levels.support)} / {money(data.levels.resistance)}
              </div>
            </div>
          </div>

          {data.position && (
            <>
              <h3>Position sizing for your budget</h3>
              <div className="position-box">
                {data.position.quantity > 0 ? (
                  <>
                    Buy about <strong>{data.position.quantity} shares</strong> (
                    {money(data.position.amount)},{" "}
                    {data.position.pct_of_budget}% of your budget). If the stop is
                    hit you would lose about{" "}
                    <strong>{money(data.position.max_loss)}</strong> (
                    {data.position.max_loss_pct}% of your budget). Size is limited
                    by {data.position.limited_by}: risking at most{" "}
                    {data.position.risk_pct}% of the budget per trade, and at most{" "}
                    {data.position.max_weight_pct}% of it in one stock.
                  </>
                ) : (
                  data.position.note
                )}
              </div>
            </>
          )}

          <h3>What would change this view</h3>
          <ul className="reasons">
            {data.changes.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ul>

          {data.risks.length > 0 && (
            <>
              <h3>Risks to keep in mind</h3>
              <ul className="reasons">
                {data.risks.map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ul>
            </>
          )}

          <div className="sub disclaimer">
            Past patterns and backtests do not predict future results. Prices can
            gap past stops, and brokerage, taxes and slippage are not included.
            Not investment advice.
          </div>
        </>
      )}
    </div>
  );
}