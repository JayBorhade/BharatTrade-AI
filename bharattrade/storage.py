"""Local SQLite storage for historical market candles."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "market_data.sqlite3"


@contextmanager
def _connect(db_path=None):
    """Yield a SQLite connection and always close it after the transaction."""
    path = Path(db_path) if db_path else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_history(symbol, frame, source="unknown", db_path=None):
    required = ["Open", "High", "Low", "Close", "Volume"]
    if frame.empty:
        raise ValueError("Cannot cache an empty price history")
    missing = set(required).difference(frame.columns)
    if missing:
        raise ValueError(f"Cannot cache data; missing columns: {', '.join(sorted(missing))}")
    data = frame[required].copy().reset_index()
    data = data.rename(columns={data.columns[0]: "date"})
    data["date"] = pd.to_datetime(data["date"], errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
    data = data.dropna(subset=["date"])
    data["symbol"] = symbol.upper()
    data["source"] = source
    rows = [(r.symbol, r.date, float(r.Open), float(r.High), float(r.Low),
             float(r.Close), float(r.Volume), r.source) for r in data.itertuples(index=False)]
    with _connect(db_path) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS candles (
            symbol TEXT NOT NULL, date TEXT NOT NULL, open REAL, high REAL,
            low REAL, close REAL, volume REAL, source TEXT NOT NULL,
            PRIMARY KEY(symbol, date))""")
        conn.executemany("""INSERT INTO candles(symbol,date,open,high,low,close,volume,source)
            VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(symbol,date) DO UPDATE SET
            open=excluded.open, high=excluded.high, low=excluded.low,
            close=excluded.close, volume=excluded.volume, source=excluded.source""", rows)


def load_history(symbol, db_path=None):
    with _connect(db_path) as conn:
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='candles'"
        ).fetchone()
        if not exists:
            return pd.DataFrame()
        rows = conn.execute("""SELECT date,open,high,low,close,volume FROM candles
            WHERE symbol=? ORDER BY date""", (symbol.upper(),)).fetchall()
    if not rows:
        return pd.DataFrame()
    frame = pd.DataFrame(rows, columns=["Date", "Open", "High", "Low", "Close", "Volume"])
    frame["Date"] = pd.to_datetime(frame["Date"])
    return frame.set_index("Date")
