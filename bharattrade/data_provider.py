"""Yahoo Finance data adapter for research and paper trading only."""
from __future__ import annotations

import pandas as pd
import yfinance as yf


def normalize_symbol(symbol: str, exchange: str = "NSE") -> str:
    """Convert a plain Indian ticker to Yahoo Finance's exchange suffix."""
    value = symbol.strip().upper()
    if not value:
        raise ValueError("Ticker cannot be empty")
    if "." in value:
        return value
    suffix = ".BO" if exchange.upper() == "BSE" else ".NS"
    return value + suffix


def fetch_history(symbol: str, period: str = "6mo", interval: str = "1d",
                  exchange: str = "NSE") -> pd.DataFrame:
    """Fetch OHLCV history. Yahoo data may be delayed, incomplete or revised."""
    ticker = normalize_symbol(symbol, exchange)
    frame = yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=True)
    if frame.empty:
        raise ValueError(f"No market data returned for {ticker}")
    required = {"Open", "High", "Low", "Close", "Volume"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing columns for {ticker}: {', '.join(sorted(missing))}")
    return frame.dropna(subset=["Close"])
