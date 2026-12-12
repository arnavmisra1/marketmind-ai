import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
  ReferenceLine,
  Legend,
} from "recharts";

const API = "http://127.0.0.1:8000";
const tooltipStyle = { background: "#1a2029", border: "1px solid #2a3340" };
const signed = (v) => `${v >= 0 ? "+" : ""}${v}`;

export default function PredictionPanel({ symbol }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!symbol) return;
    setLoading(true);
    setError(null);
    fetch(`${API}/api/predict/${symbol}`)
      .then((r) => {
        if (!r.ok) throw new Error("failed");
        return r.json();
      })
      .then(setData)
      .catch(() => {
        setData(null);
        setError("Could not build the prediction for this stock.");
      })
      .finally(() => setLoading(false));
  }, [symbol]);

  if (!symbol) return null;

  return (
    <div className="panel prediction">
      <h2>{symbol} next-day prediction experiment</h2>
      <div className="warning">
        Experimental. Daily price direction is very hard to predict, and the
        backtest below shows how well these models really did on past data they
        had not seen. Not investment advice.
      </div>

      {loading && (
        <div className="sub">
          Training models and running the walk-forward backtest (this can take
          10 to 40 seconds)...
        </div>
      )}
      {error && <div className="error">{error}</div>}

      {data && !loading && (
        <>
          <h3>Tomorrow, according to the models</h3>
          <div className="stats">
            {data.models.map((m) => (
              <div className="stat" key={m.name}>
                <div className="label">{m.name}: chance of closing up</div>
                <div className="stat-value">{m.prob_up}%</div>
              </div>
            ))}
            <div className="stat">
              <div className="label">Typical one-day move (about 2 of 3 days)</div>
              <div className="stat-value">
                {data.typical_move.low} to {data.typical_move.high}
              </div>
              <div className="sub">±{data.typical_move.pct}% from {data.last_close}</div>
            </div>
          </div>
          <div className="sub">
            A probability near 50% means the model has no real view. The price
            range is just recent volatility, not a forecast.
          </div>

          <h3>How accurate were they? (walk-forward backtest)</h3>
          <div className="sub">
            Tested on {data.test_days} trading days ({data.test_start} to{" "}
            {data.test_end}). Each prediction used only data from before that
            day.
          </div>
          <table>
            <thead>
              <tr>
                <th>Model</th>
                <th>Accuracy</th>
                <th>Best constant guess</th>
                <th>Edge</th>
                <th>Reliable?</th>
              </tr>
            </thead>
            <tbody>
              {data.models.map((m) => (
                <tr key={m.name}>
                  <td>{m.name}</td>
                  <td>{m.accuracy}%</td>
                  <td>{m.baseline}%</td>
                  <td className={m.edge >= 0 ? "green" : "red"}>
                    {signed(m.edge)} pts
                  </td>
                  <td>{m.significant ? "Maybe" : "No"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="verdict">{data.verdict}</div>

          <h3>If you had traded on the signals</h3>
          <div className="sub">
            Hold the stock on days the model says "up", sit in cash otherwise,
            paying {data.trade_cost_pct}% per trade. Both lines start at 100.
          </div>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={data.equity}>
              <CartesianGrid stroke="#2a3340" strokeDasharray="3 3" />
              <XAxis dataKey="date" stroke="#8b949e" tick={{ fontSize: 11 }} />
              <YAxis
                stroke="#8b949e"
                domain={["auto", "auto"]}
                tick={{ fontSize: 11 }}
              />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend />
              <ReferenceLine y={100} stroke="#6e7681" strokeDasharray="4 4" />
              <Line dataKey="Buy and hold" stroke="#8b949e" dot={false} strokeWidth={2} />
              <Line dataKey="Logistic Regression" stroke="#58a6ff" dot={false} strokeWidth={2} />
              <Line dataKey="Random Forest" stroke="#d29922" dot={false} strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
          <table>
            <thead>
              <tr>
                <th>Strategy</th>
                <th>Return over test period</th>
                <th>Trades</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Buy and hold</td>
                <td className={data.buyhold_return >= 0 ? "green" : "red"}>
                  {signed(data.buyhold_return)}%
                </td>
                <td>1</td>
              </tr>
              {data.models.map((m) => (
                <tr key={m.name}>
                  <td>{m.name}</td>
                  <td className={m.strategy_return >= 0 ? "green" : "red"}>
                    {signed(m.strategy_return)}%
                  </td>
                  <td>{m.trades}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <h3>What the Random Forest looked at most</h3>
          <ul className="importance">
            {data.importances.map((f) => (
              <li key={f.feature}>
                <span>{f.feature}</span>
                <div className="bar-wrap">
                  <div
                    className="bar"
                    style={{ width: `${Math.min(100, f.importance * 4)}%` }}
                  />
                </div>
                <span className="sub">{f.importance}%</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}