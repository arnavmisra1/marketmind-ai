import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
  Legend,
} from "recharts";
import "./App.css";
import ScannerPanel from "./ScannerPanel";
import AdvisorPanel from "./AdvisorPanel";
import AnalysisPanel from "./AnalysisPanel";
import SentimentPanel from "./SentimentPanel";
import PredictionPanel from "./PredictionPanel";
import ComparePanel from "./ComparePanel";
import AllocatorPanel from "./AllocatorPanel";

const API = "http://127.0.0.1:8000";
const PERIODS = ["1mo", "3mo", "6mo", "1y"];

function IndexCard({ item }) {
  const up = item.change_pct >= 0;
  return (
    <div className="card">
      <div className="label">{item.name}</div>
      <div className="value">{item.value.toLocaleString()}</div>
      <div className={up ? "green" : "red"}>
        {up ? "▲" : "▼"} {item.change} ({item.change_pct}%)
      </div>
    </div>
  );
}

function SummaryPanel({ summary }) {
  if (!summary || !summary.breadth) return null;
  const { outlook, headline, breadth, sectors, unusual } = summary;
  const total = breadth.advancers + breadth.decliners + breadth.unchanged;
  const advPct = (breadth.advancers / total) * 100;
  const decPct = (breadth.decliners / total) * 100;

  return (
    <section className="panel summary">
      <div className="summary-top">
        <h2>Daily Market Summary</h2>
        <span className={`badge ${outlook.toLowerCase()}`}>{outlook}</span>
      </div>
      <p className="headline">{headline}</p>

      <div className="breadth-label">
        <span className="green">{breadth.advancers} advancing</span>
        <span className="red">{breadth.decliners} declining</span>
      </div>
      <div className="breadth-bar">
        <div className="adv" style={{ width: `${advPct}%` }} />
        <div className="dec" style={{ width: `${decPct}%` }} />
      </div>

      <div className="summary-grid">
        <div>
          <h3>Sector performance</h3>
          <table>
            <tbody>
              {sectors.map((s) => (
                <tr key={s.sector}>
                  <td>{s.sector}</td>
                  <td className={s.change_pct >= 0 ? "green" : "red"}>
                    {s.change_pct >= 0 ? "+" : ""}
                    {s.change_pct}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div>
          <h3>Unusual activity</h3>
          {unusual.length === 0 && (
            <div className="sub">Nothing unusual today.</div>
          )}
          <ul className="unusual">
            {unusual.map((u) => (
              <li key={u.symbol}>
                <strong>{u.symbol}</strong>{" "}
                <span className={u.change_pct >= 0 ? "green" : "red"}>
                  {u.change_pct >= 0 ? "+" : ""}
                  {u.change_pct}%
                </span>
                <div className="sub">{u.reason}</div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

function MoversTable({ title, rows, onSelect, selected }) {
  return (
    <div className="panel">
      <h2>{title}</h2>
      <table>
        <thead>
          <tr>
            <th>Symbol</th>
            <th>Open</th>
            <th>Close</th>
            <th>Change %</th>
            <th>Volume</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr
              key={r.symbol}
              className={`clickable ${selected === r.symbol ? "selected" : ""}`}
              onClick={() => onSelect(r.symbol)}
            >
              <td>{r.symbol}</td>
              <td>{r.open}</td>
              <td>{r.close}</td>
              <td className={r.change_pct >= 0 ? "green" : "red"}>
                {r.change_pct}%
              </td>
              <td>{r.volume.toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function StockChart({ symbol, symbols, onSelect }) {
  const [period, setPeriod] = useState("3mo");
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!symbol) return;
    setLoading(true);
    fetch(`${API}/api/history/${symbol}?period=${period}`)
      .then((r) => r.json())
      .then((d) => setData(Array.isArray(d) ? d : []))
      .catch(() => setData([]))
      .finally(() => setLoading(false));
  }, [symbol, period]);

  return (
    <div className="panel chart-panel">
      <div className="chart-header">
        <h2>{symbol ? `${symbol} price chart` : "Price chart"}</h2>
        <div className="controls">
          <select
            value={symbol || ""}
            onChange={(e) => onSelect(e.target.value)}
          >
            <option value="" disabled>
              Choose a stock
            </option>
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

      {!symbol && (
        <div className="sub">Click a stock in a table or pick one above.</div>
      )}
      {loading && <div className="sub">Loading chart...</div>}

      {symbol && data.length > 0 && (
        <ResponsiveContainer width="100%" height={340}>
          <LineChart data={data}>
            <CartesianGrid stroke="#2a3340" strokeDasharray="3 3" />
            <XAxis dataKey="date" stroke="#8b949e" tick={{ fontSize: 12 }} />
            <YAxis
              stroke="#8b949e"
              domain={["auto", "auto"]}
              tick={{ fontSize: 12 }}
            />
            <Tooltip
              contentStyle={{ background: "#1a2029", border: "1px solid #2a3340" }}
            />
            <Legend />
            <Line
              type="monotone"
              dataKey="close"
              name="Close"
              stroke="#58a6ff"
              dot={false}
              strokeWidth={2}
            />
            <Line
              type="monotone"
              dataKey="sma20"
              name="20-day avg"
              stroke="#d29922"
              dot={false}
              strokeWidth={1.5}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}

export default function App() {
  const [indices, setIndices] = useState([]);
  const [movers, setMovers] = useState({ gainers: [], losers: [] });
  const [summary, setSummary] = useState(null);
  const [symbols, setSymbols] = useState([]);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState(null);
  const [updated, setUpdated] = useState(null);

  async function loadData() {
    try {
      const [idxRes, movRes, snapRes, sumRes] = await Promise.all([
        fetch(`${API}/api/indices`),
        fetch(`${API}/api/movers?n=10`),
        fetch(`${API}/api/snapshot`),
        fetch(`${API}/api/summary`),
      ]);
      setIndices(await idxRes.json());
      setMovers(await movRes.json());
      const snap = await snapRes.json();
      setSymbols(snap.map((s) => s.symbol).sort());
      setSummary(await sumRes.json());
      setUpdated(new Date().toLocaleTimeString());
      setError(null);
    } catch (e) {
      setError("Could not reach the backend. Is uvicorn running?");
    }
  }

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 60000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="app">
      <header>
        <h1>MarketMind AI</h1>
        <div className="sub">
          {updated ? `Last updated ${updated}` : "Loading..."}
        </div>
      </header>

      {error && <div className="error">{error}</div>}

      <section className="cards">
        {indices.map((i) => (
          <IndexCard key={i.name} item={i} />
        ))}
      </section>

      <SummaryPanel summary={summary} />
      <ScannerPanel onSelect={setSelected} />
            <ScannerPanel onSelect={setSelected} />
      <AllocatorPanel onSelect={setSelected} />

      <section className="tables">
        <MoversTable
          title="Top 10 Gainers"
          rows={movers.gainers}
          onSelect={setSelected}
          selected={selected}
        />
        <MoversTable
          title="Top 10 Losers"
          rows={movers.losers}
          onSelect={setSelected}
          selected={selected}
        />
      </section>

      <StockChart symbol={selected} symbols={symbols} onSelect={setSelected} />
      <AdvisorPanel symbol={selected} />
      <AnalysisPanel symbol={selected} />
      <SentimentPanel symbol={selected} />
      <PredictionPanel symbol={selected} />
      <ComparePanel symbols={symbols} />
    </div>
  );
}