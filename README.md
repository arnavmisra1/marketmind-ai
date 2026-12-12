# MarketMind AI

An AI-powered stock market reader for the Indian market (NIFTY 50), built with **FastAPI**, **React**, **scikit-learn** and **FinBERT**.

MarketMind AI pulls market data, summarises the trading day, analyses individual stocks with technical indicators, reads financial news with an NLP model, and runs next-day direction models through an honest walk-forward backtest, so you can see how well they really perform before trusting any of them.

> **Educational project. Nothing in this app is investment advice.** See [Limitations and honesty notes](#limitations-and-honesty-notes).

---

## Table of contents

1. [Features](#features)
2. [Screenshots](#screenshots)
3. [Tech stack](#tech-stack)
4. [Architecture](#architecture)
5. [Project structure](#project-structure)
6. [Getting started](#getting-started)
7. [API reference](#api-reference)
8. [How it works](#how-it-works)
9. [Configuration](#configuration)
10. [Limitations and honesty notes](#limitations-and-honesty-notes)
11. [Troubleshooting](#troubleshooting)
12. [Roadmap](#roadmap)
13. [Disclaimer](#disclaimer)

---

## Features

### Market reader
- Live (delayed) data for the **NIFTY 50** stocks via Yahoo Finance
- Index cards for **NIFTY 50**, **SENSEX** and **NASDAQ** with change and percentage change
- **Top 10 gainers and top 10 losers** with open, close, % change and volume
- Auto-refresh every 60 seconds
- Interactive price chart (1 month, 3 months, 6 months, 1 year) with a 20-day moving average
- Click any stock in the tables, or pick one from the dropdown

### Daily market summary
- Overall outlook badge: **Bullish / Neutral / Bearish**
- Market breadth (advancing vs declining stocks)
- Sector-wise performance
- Unusual activity detection (volume spikes and large price moves)
- An auto-generated written headline

### Technical analysis
- RSI (14), MACD (12, 26, 9), 20 and 50-day moving averages, Bollinger Bands
- Support and resistance levels (60-day low and high)
- Annualised volatility and a 1 to 10 risk score
- A rule-based trend signal with a plain-English explanation of **why**
- Charts for price with Bollinger Bands, RSI and MACD

### Stock comparison
- Compare any two NIFTY 50 stocks side by side
- Performance chart with both stocks rebased to 100
- Returns (1, 3, 6 months and selected period), maximum drawdown, volatility, risk score, RSI and trend
- Correlation between the two stocks and a note on diversification
- Plain-English summary of which stock came out ahead on each measure

### News sentiment (NLP)
- Fetches recent headlines from Google News RSS
- Scores each headline with **FinBERT** (`ProsusAI/finbert`), a BERT model fine-tuned on financial text
- Overall sentiment score from -1 to +1 mapped to Extremely Bearish, Bearish, Neutral, Bullish or Extremely Bullish
- Every headline shown with its own label and score, linked to the source

### Prediction experiments
- Two models predict whether a stock closes **up or down tomorrow**: **Logistic Regression** and **Random Forest**
- **Walk-forward backtest**: models are retrained as time moves forward and only ever predict data they have not seen
- Accuracy compared against the **best constant guess**, with a significance check
- A simulated long-or-cash strategy that pays trading costs, compared with buy-and-hold
- Feature importances from the Random Forest for explainability
- The panel reports clearly when the models show no reliable edge, which is the common result

---

## Screenshots

Add screenshots to a `docs/screenshots/` folder and reference them here:

```markdown
![Dashboard](docs/screenshots/dashboard.png)
![Technical analysis](docs/screenshots/analysis.png)
![News sentiment](docs/screenshots/sentiment.png)
![Prediction backtest](docs/screenshots/prediction.png)
```

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Recharts, plain CSS |
| Backend | Python 3.10+, FastAPI, Uvicorn |
| Data | yfinance (Yahoo Finance), pandas, NumPy |
| Machine learning | scikit-learn (Logistic Regression, Random Forest) |
| NLP | Hugging Face Transformers, PyTorch (CPU), FinBERT |
| News | Google News RSS |

---

## Architecture

```
+---------------------+        HTTP / JSON         +--------------------------------+
|  React dashboard    |  <---------------------->  |  FastAPI backend               |
|  (Vite, Recharts)   |      localhost:5173        |  localhost:8000                |
|                     |                            |                                |
|  - SummaryPanel     |                            |  market.py      snapshot,      |
|  - MoversTable      |                            |                 indices,       |
|  - StockChart       |                            |                 summary        |
|  - AnalysisPanel    |                            |  indicators.py  RSI, MACD, ... |
|  - SentimentPanel   |                            |  compare.py     two-stock view |
|  - PredictionPanel  |                            |  sentiment.py   FinBERT        |
|  - ComparePanel     |                            |  predict.py     ML + backtest  |
+---------------------+                            |  + in-memory caching           |
                                                   +---------------+----------------+
                                                                   |
                                         +-------------------------+----------------+
                                         |                                          |
                                  Yahoo Finance                              Google News RSS
                                 (prices, volume)                               (headlines)
```

The backend fetches and processes everything and caches results in memory so the free data sources are not hit on every request. The frontend only displays what the API returns.

---

## Project structure

```
marketmind-ai/
├── README.md
├── .gitignore
├── backend/
│   ├── main.py            # FastAPI app, routes and caching
│   ├── market.py          # NIFTY 50 list, sectors, snapshot, indices, history, daily summary
│   ├── indicators.py      # Technical indicators, trend signal, risk score
│   ├── compare.py         # Two-stock comparison
│   ├── sentiment.py       # Google News fetch and FinBERT scoring
│   └── predict.py         # Features, models, walk-forward backtest
└── frontend/
    ├── package.json
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx              # Layout, data loading, summary, movers, price chart
        ├── App.css
        ├── AnalysisPanel.jsx    # Technical analysis
        ├── SentimentPanel.jsx   # News sentiment
        ├── PredictionPanel.jsx  # Prediction backtest
        └── ComparePanel.jsx     # Stock comparison
```

---

## Getting started

### Prerequisites

- **Python 3.10 or newer** (developed on 3.13)
- **Node.js** (LTS) and npm
- **Git**
- About 2 GB of free disk space (PyTorch and the FinBERT model are large)
- An internet connection (market data, news and the first model download)

### 1. Clone the repository

```bash
git clone https://github.com/arnavmisra1/marketmind-ai.git
cd marketmind-ai
```

### 2. Set up the backend

```powershell
cd backend
python -m venv venv
```

Activate the virtual environment:

- **Windows (PowerShell or cmd):** `venv\Scripts\activate`
- **macOS / Linux:** `source venv/bin/activate`

> On Windows PowerShell, if activation is blocked, run
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Command Prompt.

Install the dependencies:

```bash
pip install fastapi uvicorn yfinance pandas numpy requests scikit-learn
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install transformers
```

The CPU-only PyTorch build is enough for this project. FinBERT (about 440 MB) is downloaded automatically the first time sentiment is requested.

Start the API:

```bash
uvicorn main:app --reload
```

The API is now at `http://127.0.0.1:8000`. Interactive docs are at `http://127.0.0.1:8000/docs`.

### 3. Set up the frontend

Open a **second terminal**:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

You need both terminals running: uvicorn for the backend and Vite for the frontend.

### 4. Try the modules from the command line

Each backend module can be run on its own, which is useful for debugging:

```bash
python market.py       # gainers, losers and indices
python sentiment.py    # headlines and FinBERT scores for INFY
python predict.py      # backtest for INFY
```

---

## API reference

Base URL: `http://127.0.0.1:8000`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/api/snapshot` | Latest open, close, % change, volume, average volume and volume ratio for every tracked stock |
| GET | `/api/movers?n=10` | Top `n` gainers and losers |
| GET | `/api/indices` | NIFTY 50, SENSEX and NASDAQ |
| GET | `/api/summary` | Outlook, breadth, sector performance, unusual activity, headline |
| GET | `/api/history/{symbol}?period=3mo` | Daily OHLCV and 20-day average. `period`: `1mo`, `3mo`, `6mo`, `1y` |
| GET | `/api/analysis/{symbol}` | Indicators, trend signal, reasons, risk score, support and resistance, chart series |
| GET | `/api/compare?a=INFY&b=TCS&period=6mo` | Side-by-side comparison of two stocks |
| GET | `/api/sentiment/{symbol}` | FinBERT sentiment over recent headlines |
| GET | `/api/predict/{symbol}` | Model predictions and walk-forward backtest results |

Symbols are NSE tickers without the `.NS` suffix (for example `RELIANCE`, `INFY`, `M&M`). Unknown symbols return `404`.

Example:

```bash
curl "http://127.0.0.1:8000/api/analysis/RELIANCE"
```

---

## How it works

### Data and tickers

Prices come from Yahoo Finance through `yfinance`, using the `.NS` suffix for NSE. The NIFTY 50 list lives in `market.py` and is mapped to sectors in the same file. Symbols with no data are skipped safely instead of crashing the app.

### Daily market summary

A rule-based summary, not a model:

- **Outlook:** *Bullish* when the NIFTY 50 is up more than 0.5% **and** more than 60% of stocks advanced; *Bearish* when it is down more than 0.5% **and** fewer than 40% advanced; otherwise *Neutral*.
- **Sector performance:** average % change of the stocks in each sector.
- **Unusual activity:** volume at least 1.5 times the 20-day average, or a price move of 3% or more.

### Technical analysis and signal

Indicators are computed with pandas (RSI with Wilder smoothing, MACD from exponential moving averages, Bollinger Bands from a 20-day average and 2 standard deviations).

The trend signal is a transparent vote. Each rule adds +1 (bullish) or -1 (bearish):

| Rule | Bullish | Bearish |
|---|---|---|
| RSI | below 30 (oversold) | above 70 (overbought) |
| Price vs 50-day average | above | below |
| 20-day vs 50-day average | above | below |
| MACD vs its signal line | above | below |

A total of **+2 or more is Bullish**, **-2 or less is Bearish**, anything else is **Neutral**. The reasons are returned alongside the signal so the result is explainable.

The **risk score (1 to 10)** is derived from annualised volatility of recent daily returns. It is a rough guide, not a full risk model.

### News sentiment

1. Search Google News RSS for the company name over the last 14 days (up to 10 unique headlines).
2. Run each headline through FinBERT, which outputs probabilities for positive, neutral and negative.
3. Headline score = `P(positive) - P(negative)`, in the range -1 to +1.
4. The overall score is the average, mapped to a label: above 0.6 Extremely Bullish, above 0.2 Bullish, between -0.2 and 0.2 Neutral, below -0.2 Bearish, below -0.6 Extremely Bearish.

The model loads once, on first use, and stays in memory.

### Prediction and backtesting

**Task:** predict whether tomorrow's close will be higher than today's close.

**Features** (all computed only from information available at the close of day *t*): today's return and the two previous returns, 5, 10 and 20-day returns, RSI, MACD histogram, distance from the 20 and 50-day averages, 20-day volatility and volume relative to its 20-day average.

**Models:**
- Logistic Regression (with feature scaling)
- Random Forest (200 trees, max depth 5, minimum 20 samples per leaf)

**Walk-forward backtest:**
- 5 years of daily data
- The first 500 trading days (about 2 years) are used only for training
- From then on the model predicts the next 20 days, then is retrained with the new data and moves forward
- Every prediction in the test uses only data from before that day, so there is no look-ahead leakage

**How results are judged:**
- **Accuracy** is compared with the **best constant guess** (always predicting the more common outcome). A stock that rises 53% of days already gives 53% accuracy for free.
- **Edge** = accuracy minus that baseline. The edge is called reliable ("Maybe") only if it exceeds about 2 standard errors; otherwise the panel says there is no reliable edge.
- **Strategy simulation:** hold the stock on days the model says "up", sit in cash otherwise, and pay **0.1% per position change**. It is compared against buy-and-hold over the same test period.

**Output for tomorrow:** the probability of closing up from each model, plus a typical one-day move range based on recent volatility. The range is a description of recent behaviour, not a forecast.

### Stock comparison

Both stocks are aligned on dates where both traded, rebased to 100 at the start of the selected period, and compared on returns, maximum drawdown, volatility, risk score, RSI and trend. Correlation is computed from daily returns.

### Caching

| Data | Cache time |
|---|---|
| Snapshot, indices | 60 seconds |
| Price history, analysis, comparison | 5 minutes |
| News sentiment | 10 minutes |
| Prediction backtest | 1 hour |

---

## Configuration

Most settings are constants near the top of each backend file:

| Setting | File | Meaning |
|---|---|---|
| `NIFTY_STOCKS`, `SECTORS` | `market.py` | Tracked stocks and their sectors |
| `INDICES` | `market.py` | Index tickers |
| `CACHE_SECONDS` | `main.py` | Snapshot and index cache time |
| `COMPANY_NAMES` | `sentiment.py` | Search terms used for news |
| `TRADE_COST`, `MIN_TRAIN`, `STEP` | `predict.py` | Trading cost, minimum training days, retraining interval |
| `API` | `frontend/src/*.jsx` | Backend URL (default `http://127.0.0.1:8000`) |

CORS is configured in `main.py` for `localhost:5173` and `localhost:3000`. Add your own origin there if you deploy the frontend elsewhere.

---

## Limitations and honesty notes

- **Not investment advice.** This is a learning project. Do not trade real money based on it.
- **Data quality.** `yfinance` is an unofficial interface to Yahoo Finance. Data can be delayed, incomplete or occasionally wrong, and the library can break when Yahoo changes things. For anything serious, use a licensed data feed.
- **Index changes.** The NIFTY 50 is rebalanced and companies are renamed or demerged (for example Tata Motors split, and its passenger vehicle business now trades as `TMPV`). Stocks without data are skipped, and the ticker list needs occasional updating.
- **Predicting daily direction is very hard.** Expect the models to land close to a coin flip. The backtest exists to show this honestly. A good-looking result on one stock is usually luck. Check several stocks and be sceptical.
- **Backtests are not guarantees.** Results depend on the period tested and the modelling choices made. Overfitting, regime changes and trading costs can wipe out apparent edges. Testing several models and stocks also raises the chance of finding a lucky one.
- **Sentiment is noisy.** It uses headline text only, with no article body, no source weighting and no check for duplicate stories. A positive headline does not mean the price will rise.
- **Rule-based pieces are simple on purpose.** The market outlook, trend signal and risk score are transparent heuristics, not validated models.
- **Regulation.** If you ever offer personalised investment advice to others in India, look into SEBI registration and regulatory requirements. This project does not do that.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ImportError: cannot import name ... from 'market'` | A stray `from market import ...` line inside `market.py` creates a circular import. That line belongs only in `main.py`. |
| `Failed to resolve import "./AnalysisPanel"` (or another panel) | The `.jsx` file is missing, misspelled or not in `frontend/src`. On Windows, check it was not saved as `.jsx.txt`. |
| Dashboard shows "Could not reach the backend" | Start the backend with `uvicorn main:app --reload` from the `backend` folder with the venv active. |
| `No data found, symbol may be delisted` for a ticker | The ticker changed or Yahoo has no data. Update `NIFTY_STOCKS` and `SECTORS`. The app skips it meanwhile. |
| Venv will not activate in PowerShell | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or use Command Prompt. |
| `torch` fails to install | Check your Python version. Very new Python releases can lag behind PyTorch support. Use the CPU index URL shown above. |
| Sentiment panel is slow the first time | FinBERT is downloading and loading. Later requests are fast. |
| Prediction panel takes a while | It trains and backtests two models. The first request for a stock takes 10 to 40 seconds, then it is cached for an hour. |
| Weekend or holiday data looks stale | Values come from the last trading session. This is expected. |
| `git push` rejected | Run `git pull origin main --rebase`, then push again. |

---

## Roadmap

- [x] **Phase 1: Market reader** (live data, gainers and losers, indices, charts, daily summary)
- [x] **Phase 2: AI intelligence** (technical analysis, stock comparison, FinBERT sentiment, prediction models with backtesting)
- [ ] **Phase 3: Investment advisor** (explainable BUY / HOLD / SELL assessments combining technical, sentiment and prediction signals; risk analysis; budget allocation; entry, exit and stop-loss estimates)
- [ ] **Phase 4: Advanced features** (market-aware chatbot, virtual portfolio, paper trading, price alerts, automated daily reports)
- [ ] **Phase 5: Deployment** (Docker, hosting, live data integration, user authentication)

Ideas for later: fundamentals (P/E, EPS, debt), FII/DII data, an XGBoost model, longer prediction horizons with proper uncertainty ranges, a PostgreSQL store for history, and a breakout detector.

---

## Disclaimer

MarketMind AI is built for education and research. It does not provide financial, investment, tax or legal advice. Market data and model outputs may be inaccurate, delayed or incomplete. Past performance, including every backtest shown in this app, does not predict future results. You are responsible for your own investment decisions.

---

## Author

Built by Arnav as an AI/ML portfolio project. GitHub: [arnavmisra1](https://github.com/arnavmisra1)
