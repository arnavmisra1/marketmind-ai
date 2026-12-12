import threading
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import requests

# Search terms for Google News (tickers alone give poor results)
COMPANY_NAMES = {
    "ADANIENT": "Adani Enterprises", "ADANIPORTS": "Adani Ports",
    "APOLLOHOSP": "Apollo Hospitals", "ASIANPAINT": "Asian Paints",
    "AXISBANK": "Axis Bank", "BAJAJ-AUTO": "Bajaj Auto",
    "BAJFINANCE": "Bajaj Finance", "BAJAJFINSV": "Bajaj Finserv",
    "BEL": "Bharat Electronics", "BHARTIARTL": "Bharti Airtel",
    "CIPLA": "Cipla", "COALINDIA": "Coal India",
    "DRREDDY": "Dr Reddy's Laboratories", "EICHERMOT": "Eicher Motors",
    "ETERNAL": "Eternal Zomato", "GRASIM": "Grasim Industries",
    "HCLTECH": "HCL Technologies", "HDFCBANK": "HDFC Bank",
    "HDFCLIFE": "HDFC Life", "HINDALCO": "Hindalco",
    "HINDUNILVR": "Hindustan Unilever", "ICICIBANK": "ICICI Bank",
    "INDUSINDBK": "IndusInd Bank", "INFY": "Infosys",
    "ITC": "ITC Limited", "JIOFIN": "Jio Financial Services",
    "JSWSTEEL": "JSW Steel", "KOTAKBANK": "Kotak Mahindra Bank",
    "LT": "Larsen & Toubro", "M&M": "Mahindra & Mahindra",
    "MARUTI": "Maruti Suzuki", "NESTLEIND": "Nestle India",
    "NTPC": "NTPC", "ONGC": "ONGC",
    "POWERGRID": "Power Grid Corporation", "RELIANCE": "Reliance Industries",
    "SBILIFE": "SBI Life Insurance", "SHRIRAMFIN": "Shriram Finance",
    "SBIN": "State Bank of India", "SUNPHARMA": "Sun Pharma",
    "TCS": "Tata Consultancy Services", "TATACONSUM": "Tata Consumer Products",
    "TMPV": "Tata Motors Passenger Vehicles", "TATASTEEL": "Tata Steel",
    "TECHM": "Tech Mahindra", "TITAN": "Titan Company",
    "TRENT": "Trent Tata", "ULTRACEMCO": "UltraTech Cement",
    "WIPRO": "Wipro",
}

_pipe = None
_lock = threading.Lock()


def get_pipeline():
    """Load FinBERT once, the first time it is needed."""
    global _pipe
    with _lock:
        if _pipe is None:
            from transformers import pipeline
            _pipe = pipeline(
                "text-classification",
                model="ProsusAI/finbert",
                top_k=None,  # return probabilities for all 3 classes
            )
    return _pipe


def fetch_headlines(symbol: str, limit: int = 10):
    name = COMPANY_NAMES.get(symbol, symbol)
    query = quote_plus(f'"{name}" stock when:14d')
    url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"

    resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    root = ET.fromstring(resp.content)

    items, seen = [], set()
    for item in root.iter("item"):
        raw = (item.findtext("title") or "").strip()
        # Google News titles look like "Headline text - Source name"
        title, _, source = raw.rpartition(" - ")
        if not title:
            title, source = raw, ""
        if not title or title in seen:
            continue
        seen.add(title)

        try:
            published = parsedate_to_datetime(item.findtext("pubDate")).strftime("%d %b %Y")
        except Exception:
            published = ""

        items.append({
            "title": title,
            "source": source,
            "published": published,
            "url": item.findtext("link") or "",
        })
        if len(items) >= limit:
            break
    return items


def label_for(score: float):
    """Map a score in [-1, 1] to the 5-level scale and a colour tone."""
    if score > 0.6:
        return "Extremely Bullish", "bullish"
    if score > 0.2:
        return "Bullish", "bullish"
    if score > -0.2:
        return "Neutral", "neutral"
    if score > -0.6:
        return "Bearish", "bearish"
    return "Extremely Bearish", "bearish"


def get_sentiment(symbol: str):
    company = COMPANY_NAMES.get(symbol, symbol)
    headlines = fetch_headlines(symbol)

    if not headlines:
        return {
            "symbol": symbol,
            "company": company,
            "score": None,
            "label": "No recent news found",
            "tone": "neutral",
            "counts": {"positive": 0, "neutral": 0, "negative": 0},
            "headlines": [],
        }

    pipe = get_pipeline()
    results = pipe([h["title"] for h in headlines], truncation=True, max_length=128)

    counts = {"positive": 0, "neutral": 0, "negative": 0}
    scores = []
    for h, res in zip(headlines, results):
        probs = {d["label"].lower(): d["score"] for d in res}
        score = probs.get("positive", 0) - probs.get("negative", 0)
        top = max(probs, key=probs.get)
        counts[top] += 1
        scores.append(score)
        h["sentiment"] = top
        h["score"] = round(score, 2)

    overall = sum(scores) / len(scores)
    label, tone = label_for(overall)

    return {
        "symbol": symbol,
        "company": company,
        "score": round(overall, 2),
        "label": label,
        "tone": tone,
        "counts": counts,
        "headlines": headlines,
    }


if __name__ == "__main__":
    result = get_sentiment("INFY")
    print(result["company"], "->", result["label"], result["score"])
    print(result["counts"])
    for h in result["headlines"]:
        print(f"  [{h['sentiment']:8}] {h['score']:+.2f}  {h['title']}")