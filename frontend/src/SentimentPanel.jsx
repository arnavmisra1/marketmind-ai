import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

export default function SentimentPanel({ symbol }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!symbol) return;
    setLoading(true);
    setError(null);
    fetch(`${API}/api/sentiment/${symbol}`)
      .then((r) => {
        if (!r.ok) throw new Error("failed");
        return r.json();
      })
      .then(setData)
      .catch(() => {
        setData(null);
        setError("Could not load news sentiment for this stock.");
      })
      .finally(() => setLoading(false));
  }, [symbol]);

  if (!symbol) return null;

  const markerLeft =
    data && data.score !== null ? ((data.score + 1) / 2) * 100 : 50;

  return (
    <div className="panel sentiment">
      <div className="summary-top">
        <h2>{symbol} news sentiment</h2>
        {data && <span className={`badge ${data.tone}`}>{data.label}</span>}
      </div>

      {loading && (
        <div className="sub">
          Reading headlines and scoring them (the first run loads the model and
          can take a while)...
        </div>
      )}
      {error && <div className="error">{error}</div>}

      {data && !loading && (
        <>
          {data.score !== null && (
            <>
              <div className="meter">
                <div className="marker" style={{ left: `${markerLeft}%` }} />
              </div>
              <div className="meter-labels">
                <span>Bearish (-1)</span>
                <span>Score: {data.score}</span>
                <span>Bullish (+1)</span>
              </div>
              <div className="sub">
                {data.counts.positive} positive, {data.counts.neutral} neutral,{" "}
                {data.counts.negative} negative headlines
              </div>
            </>
          )}

          <ul className="headlines">
            {data.headlines.map((h, i) => (
              <li key={i}>
                <span className={`dot ${h.sentiment}`} />
                <div>
                  <a href={h.url} target="_blank" rel="noopener noreferrer">
                    {h.title}
                  </a>
                  <div className="sub">
                    {h.source} {h.published && `· ${h.published}`} · {h.sentiment}{" "}
                    ({h.score >= 0 ? "+" : ""}
                    {h.score})
                  </div>
                </div>
              </li>
            ))}
          </ul>

          <div className="sub disclaimer">
            Scored by FinBERT on headline text only, so it is noisy. A positive
            headline does not mean the price will rise. For learning and
            research, not investment advice.
          </div>
        </>
      )}
    </div>
  );
}