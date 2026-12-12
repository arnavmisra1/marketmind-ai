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

export default function AnalysisPanel({ symbol }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!symbol) return;
    setLoading(true);
    setError(null);
    fetch(`${API}/api/analysis/${symbol}`)
      .then((r) => {
        if (!r.ok) throw new Error("failed");
        return r.json();
      })
      .then(setData)
      .catch(() => {
        setData(null);
        setError("Could not load analysis for this stock.");
      })
      .finally(() => setLoading(false));
  }, [symbol]);

  if (!symbol) return null;

  return (
    <div className="panel analysis">
      <div className="summary-top">
        <h2>{symbol} technical analysis</h2>
        {data && (
          <span className={`badge ${data.trend.toLowerCase()}`}>
            {data.trend}
          </span>
        )}
      </div>

      {loading && <div className="sub">Analysing...</div>}
      {error && <div className="error">{error}</div>}

      {data && !loading && (
        <>
          <div className="stats">
            <div className="stat">
              <div className="label">Last close</div>
              <div className="stat-value">{data.close}</div>
            </div>
            <div className="stat">
              <div className="label">RSI (14)</div>
              <div className="stat-value">{data.rsi}</div>
            </div>
            <div className="stat">
              <div className="label">Volatility (annual)</div>
              <div className="stat-value">{data.volatility_pct}%</div>
            </div>
            <div className="stat">
              <div className="label">Risk score</div>
              <div className="stat-value">{data.risk_score}/10</div>
            </div>
            <div className="stat">
              <div className="label">Support (60d low)</div>
              <div className="stat-value">{data.support}</div>
            </div>
            <div className="stat">
              <div className="label">Resistance (60d high)</div>
              <div className="stat-value">{data.resistance}</div>
            </div>
          </div>

          <h3>Why this signal</h3>
          <ul className="reasons">
            {data.reasons.map((reason, i) => (
              <li key={i}>{reason}</li>
            ))}
          </ul>

          <h3>Price with Bollinger Bands</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={data.series}>
              <CartesianGrid stroke="#2a3340" strokeDasharray="3 3" />
              <XAxis dataKey="date" stroke="#8b949e" tick={{ fontSize: 11 }} />
              <YAxis
                stroke="#8b949e"
                domain={["auto", "auto"]}
                tick={{ fontSize: 11 }}
              />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend />
              <Line dataKey="close" name="Close" stroke="#58a6ff" dot={false} strokeWidth={2} />
              <Line dataKey="sma20" name="SMA 20" stroke="#d29922" dot={false} />
              <Line dataKey="sma50" name="SMA 50" stroke="#a371f7" dot={false} />
              <Line dataKey="bb_upper" name="Upper band" stroke="#6e7681" dot={false} strokeDasharray="4 4" />
              <Line dataKey="bb_lower" name="Lower band" stroke="#6e7681" dot={false} strokeDasharray="4 4" />
            </LineChart>
          </ResponsiveContainer>

          <h3>RSI</h3>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={data.series}>
              <CartesianGrid stroke="#2a3340" strokeDasharray="3 3" />
              <XAxis dataKey="date" stroke="#8b949e" tick={{ fontSize: 11 }} />
              <YAxis stroke="#8b949e" domain={[0, 100]} tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <ReferenceLine y={70} stroke="#f85149" strokeDasharray="4 4" />
              <ReferenceLine y={30} stroke="#3fb950" strokeDasharray="4 4" />
              <Line dataKey="rsi" name="RSI" stroke="#58a6ff" dot={false} strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>

          <h3>MACD</h3>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={data.series}>
              <CartesianGrid stroke="#2a3340" strokeDasharray="3 3" />
              <XAxis dataKey="date" stroke="#8b949e" tick={{ fontSize: 11 }} />
              <YAxis stroke="#8b949e" domain={["auto", "auto"]} tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend />
              <ReferenceLine y={0} stroke="#6e7681" />
              <Line dataKey="macd" name="MACD" stroke="#58a6ff" dot={false} strokeWidth={2} />
              <Line dataKey="macd_signal" name="Signal" stroke="#d29922" dot={false} />
            </LineChart>
          </ResponsiveContainer>

          <div className="sub disclaimer">
            Rule-based technical signals for learning and research. This is not
            investment advice.
          </div>
        </>
      )}
    </div>
  );
}