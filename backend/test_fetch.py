import yfinance as yf

# ".NS" = NSE (India). BSE uses ".BO"
stock = yf.Ticker("RELIANCE.NS")
data = stock.history(period="5d")

print(data[["Open", "High", "Low", "Close", "Volume"]])