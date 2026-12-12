"""Lightweight daily technical scanner; signals are research observations."""
from __future__ import annotations

import pandas as pd

from bharattrade.data_provider import fetch_history


def add_indicators(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with EMA, RSI, MACD and relative-volume indicators."""
    required = {"Close", "Volume"}
    if not required.issubset(frame.columns):
        raise ValueError("Input data must contain Close and Volume columns")
    if len(frame) < 50:
        raise ValueError("At least 50 daily candles are required")

    data = frame.copy()
    close = data["Close"].astype(float)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    data["RSI14"] = 100 - (100 / (1 + rs))
    data.loc[(avg_loss == 0) & (avg_gain > 0), "RSI14"] = 100
    data.loc[(avg_loss == 0) & (avg_gain == 0), "RSI14"] = 50

    data["EMA20"] = close.ewm(span=20, adjust=False).mean()
    data["EMA50"] = close.ewm(span=50, adjust=False).mean()
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    data["MACD"] = ema12 - ema26
    data["MACD_SIGNAL"] = data["MACD"].ewm(span=9, adjust=False).mean()
    data["VOLUME_AVG20"] = data["Volume"].rolling(20).mean()
    data["VOLUME_RATIO"] = data["Volume"] / data["VOLUME_AVG20"].replace(0, float("nan"))
    return data


def analyse_symbol(symbol: str, exchange: str = "NSE", period: str = "6mo") -> dict:
    """Fetch and score one ticker using the latest completed available daily bar."""
    history = fetch_history(symbol, period=period, interval="1d", exchange=exchange)
    data = add_indicators(history).dropna(subset=["RSI14", "EMA50", "MACD_SIGNAL", "VOLUME_RATIO"])
    if data.empty:
        raise ValueError(f"Not enough usable indicator data for {symbol}")
    row = data.iloc[-1]
    price = float(row["Close"])
    score = 0
    reasons: list[str] = []

    if price > float(row["EMA20"]) > float(row["EMA50"]):
        score += 2
        reasons.append("Price above EMA20 and EMA50")
    elif price > float(row["EMA20"]):
        score += 1
        reasons.append("Price above EMA20")
    elif price < float(row["EMA20"]) < float(row["EMA50"]):
        score -= 2
        reasons.append("Price below EMA20 and EMA50")

    rsi = float(row["RSI14"])
    if 50 <= rsi <= 65:
        score += 1
        reasons.append("RSI bullish zone")
    elif rsi > 70:
        reasons.append("RSI overbought")
    elif rsi < 30:
        score -= 1
        reasons.append("RSI oversold")

    if float(row["MACD"]) > float(row["MACD_SIGNAL"]):
        score += 1
        reasons.append("MACD above signal")
    else:
        score -= 1
        reasons.append("MACD below signal")

    volume_ratio = float(row["VOLUME_RATIO"])
    if volume_ratio >= 1.5:
        score += 1
        reasons.append("Volume at least 1.5x 20-day average")

    label = "BULLISH" if score >= 3 else "BEARISH" if score <= -2 else "NEUTRAL"
    return {
        "symbol": symbol.upper(),
        "date": str(data.index[-1].date()),
        "close": price,
        "rsi14": rsi,
        "ema20": float(row["EMA20"]),
        "ema50": float(row["EMA50"]),
        "macd": float(row["MACD"]),
        "macd_signal": float(row["MACD_SIGNAL"]),
        "volume_ratio": volume_ratio,
        "score": score,
        "signal": label,
        "reasons": reasons,
    }


def scan_watchlist(symbols: list[str], exchange: str = "NSE") -> list[dict]:
    """Scan tickers independently; return successful results sorted by score."""
    results = []
    for symbol in symbols:
        try:
            results.append(analyse_symbol(symbol, exchange=exchange))
        except Exception as exc:
            results.append({"symbol": symbol.upper(), "signal": "ERROR", "error": str(exc), "score": -999})
    return sorted(results, key=lambda item: item["score"], reverse=True)
