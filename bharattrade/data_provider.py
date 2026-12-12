"""Market-data adapters and CSV import for research use."""
from __future__ import annotations
from pathlib import Path
from urllib.parse import quote
import pandas as pd
import requests
from bharattrade.storage import load_history, save_history

class DataProviderError(RuntimeError):
    """Raised when a market-data source cannot provide usable data."""

def normalize_symbol(symbol: str, exchange: str = "NSE") -> str:
    value = symbol.strip().upper()
    if not value:
        raise ValueError("Ticker cannot be empty")
    if "." in value:
        return value
    exchange = exchange.upper()
    if exchange not in {"NSE", "BSE"}:
        raise ValueError("Exchange must be NSE or BSE")
    return value + (".BO" if exchange == "BSE" else ".NS")

def import_csv_history(file_path: str | Path, symbol: str, exchange: str = "NSE",
                       db_path=None) -> int:
    """Import a Date,Open,High,Low,Close,Volume CSV into the local candle store."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")
    frame = pd.read_csv(path)
    frame.columns = [str(col).strip().lower() for col in frame.columns]
    if "date" not in frame.columns:
        first = frame.columns[0] if len(frame.columns) else ""
        if first.startswith("unnamed"):
            frame = frame.rename(columns={first: "date"})
        else:
            raise ValueError("CSV needs a Date column (or an unnamed date/index column)")
    required = ["open", "high", "low", "close", "volume"]
    missing = [col for col in required if col not in frame.columns]
    if missing:
        raise ValueError(f"CSV missing required columns: {', '.join(missing)}")
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    for col in required:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame = frame.dropna(subset=["date", *required])
    if frame.empty:
        raise ValueError("CSV contains no valid OHLCV rows")
    frame = frame.set_index("date")
    frame.columns = [col.title() for col in frame.columns]
    ticker = normalize_symbol(symbol, exchange)
    save_history(ticker, frame, source=f"CSV:{path.name}", db_path=db_path)
    return len(frame)

def _fetch_yahoo_chart(ticker: str, period: str, interval: str) -> pd.DataFrame:
    """Fetch Yahoo chart data once; do not retry HTTP 429 responses."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(ticker, safe='.')}"
    try:
        response = requests.get(url, params={"range": period, "interval": interval, "events": "div,splits"},
            headers={"User-Agent": "Mozilla/5.0 BharatTradeAI/0.3 research"}, timeout=20)
    except requests.RequestException as exc:
        raise DataProviderError(f"Yahoo network request failed: {exc}") from exc
    if response.status_code == 429:
        raise DataProviderError("Yahoo Finance rate-limited this request (HTTP 429). No retry was attempted. Use cached data or import a CSV, then try later.")
    if response.status_code in (401, 403):
        raise DataProviderError(f"Yahoo Finance denied the request (HTTP {response.status_code}).")
    if response.status_code != 200:
        raise DataProviderError(f"Yahoo Finance returned HTTP {response.status_code}.")
    try:
        payload = response.json()
        chart = payload.get("chart", {})
        if chart.get("error"):
            raise DataProviderError(f"Yahoo Finance error: {chart['error']}")
        result = chart.get("result") or []
        if not result:
            raise DataProviderError(f"Yahoo returned no history for {ticker}. Check the symbol and exchange.")
        item = result[0]
        timestamps = item.get("timestamp") or []
        quote_data = item["indicators"]["quote"][0]
        if not timestamps:
            raise DataProviderError(f"Yahoo returned zero candles for {ticker}.")
        index = pd.to_datetime(timestamps, unit="s", utc=True).tz_convert("Asia/Kolkata")
        frame = pd.DataFrame({key.title(): quote_data.get(key, []) for key in
            ("open", "high", "low", "close", "volume")}, index=index)
        frame.index.name = "Date"
        frame = frame.dropna(subset=["Close"])
        adjusted = item.get("indicators", {}).get("adjclose", [{}])[0].get("adjclose")
        if adjusted and len(adjusted) == len(frame):
            factor = pd.Series(adjusted, index=index).reindex(frame.index) / frame["Close"]
            for column in ("Open", "High", "Low", "Close"):
                frame[column] = frame[column] * factor
        return frame
    except DataProviderError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DataProviderError(f"Could not parse Yahoo Finance response for {ticker}: {exc}") from exc

def fetch_history(symbol: str, period: str = "2y", interval: str = "1d",
                  exchange: str = "NSE", provider: str = "auto",
                  refresh: bool = False) -> pd.DataFrame:
    """Cache-first data retrieval. auto prefers cache; cache never uses network."""
    ticker = normalize_symbol(symbol, exchange)
    provider = provider.lower()
    if provider not in {"auto", "cache", "yahoo"}:
        raise ValueError("Provider must be auto, cache or yahoo")
    if provider != "yahoo" and not refresh:
        cached = load_history(ticker)
        if not cached.empty:
            return cached
        if provider == "cache":
            raise DataProviderError(f"No local candles for {ticker}. Import a CSV first.")
    frame = _fetch_yahoo_chart(ticker, period, interval)
    if frame.empty:
        raise DataProviderError(f"Yahoo returned no usable OHLCV candles for {ticker}.")
    save_history(ticker, frame, source="Yahoo Finance")
    return frame
