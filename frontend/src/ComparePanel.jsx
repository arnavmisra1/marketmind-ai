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
const PERIODS = ["1mo", "3mo", "6mo", "1y"];
const tooltipStyle = { background: "#1a2029", border: "1px solid #2a3340" };

const signed = (v) => `${v >= 0 ? "+" : ""}${v}%`;

export default function ComparePanel({ symbols }) {
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [period, setPeriod] = useState("6mo");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!a || !b || a === b) {
      setData(null);
      return;
    }
    setLoading(true);
    setError(null);
    fetch(
      `${API}/api/compare?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}&period=${period}`
    )
      .then((r) => {
        if (!r.ok) throw new Error("failed");
        return r.json();
      })
      .then(setData)
      .catch(() => {
        setData(null);
        setError("Could not compare these stocks.");
      })
      .finally(() => setLoading(false));
  }, [a, b, period]);

  const rows = data
    ? [
        ["Sector", "sector", (v) => v],
        ["Last close", "close", (v) => v],
        ["1-month return", "ret_1m", signed, true],
        ["3-month return", "ret_3m", signed, true],
        ["6-month return", "ret_6m", signed, true],
        [`${data.period} return`, "period_return", signed, true],
        ["Worst drop (max drawdown)", "max_drawdown", (v) => `${v}%`],
        ["Volatility (annual)", "volatility_pct", (v) => `${v}%`],
        ["Risk score", "risk_score", (v) => `${v}/10`],
        ["RSI (14)", "rsi", (v) => v],
        ["Technical trend", "trend", (v) => v],
      ]
    : [];

  function cell(m, [, key, fmt, colour]) {
    const v = m[key];
    if (v === null || v === undefined) return <td>–</td>;
    return <td className={colour ? (v >= 0 ? "green" : "red") : ""}>{fmt(v)}</td>;
  }

  return (
    <div className="panel compare">
      <div className="chart-header">
        <h2>Compare stocks</h2>
        <div className="controls">
          <select value={a} onChange={(e) => setA(e.target.value)}>
            <option value="">Stock A</option>
            {symbols.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <span className="sub">vs</span>
          <select value={b} onChange={(e) => setB(e.target.value)}>
            <option value="">Stock B</option>
            {symbols.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          {PERIODS.map((p) => (
            <button
              key={p}
              className={p === period ? "active" : ""}
              onClick={() => setPeriod(p)}
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      {(!a || !b) && <div className="sub">Pick two stocks to compare.</div>}
      {a && b && a === b && (
        <div className="sub">Choose two different stocks.</div>
      )}
      {loading && <div className="sub">Comparing...</div>}
      {error && <div className="error">{error}</div>}

      {data && !loading && (
        <>
          <h3>Performance (both rebased to 100)</h3>
          <ResponsiveContainer width="100%" height={300}>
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
              <ReferenceLine y={100} stroke="#6e7681" strokeDasharray="4 4" />
              <Line dataKey="a" name={data.a.symbol} stroke="#58a6ff" dot={false} strokeWidth={2} />
              <Line dataKey="b" name={data.b.symbol} stroke="#d29922" dot={false} strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>

          <h3>Side by side</h3>
          <table>
            <thead>
              <tr>
                <th></th>
                <th>{data.a.symbol}</th>
                <th>{data.b.symbol}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row[1]}>
                  <td>{row[0]}</td>
                  {cell(data.a, row)}
                  {cell(data.b, row)}
                </tr>
              ))}
            </tbody>
          </table>

          <h3>How they compare</h3>
          <ul className="reasons">
            {data.edges.map((e, i) => (
              <li key={i}>{e}</li>
            ))}
          </ul>

          <div className="sub disclaimer">
            Past performance does not predict future results. For learning and
            research only, not investment advice.
          </div>
        </>
      )}
    </div>
  );
}