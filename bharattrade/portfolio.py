"""Local transaction ledger and holdings calculations for paper/research tracking."""
from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

from bharattrade.storage import DB_PATH, _connect


def record_trade(symbol, side, quantity, price, trade_date=None, fees=0.0, db_path=None):
    symbol = str(symbol).strip().upper()
    side = str(side).strip().upper()
    if not symbol:
        raise ValueError("Symbol is required")
    if side not in {"BUY", "SELL"}:
        raise ValueError("Side must be BUY or SELL")
    if isinstance(quantity, bool) or int(quantity) != quantity or quantity <= 0:
        raise ValueError("Quantity must be a positive whole number")
    if price <= 0:
        raise ValueError("Price must be greater than zero")
    if fees < 0:
        raise ValueError("Fees cannot be negative")
    trade_date = str(trade_date or date.today().isoformat())
    try:
        date.fromisoformat(trade_date)
    except ValueError as exc:
        raise ValueError("Trade date must use YYYY-MM-DD") from exc

    with _connect(db_path) as conn:
        _ensure_schema(conn)
        if side == "SELL":
            qty_held = _quantity_held(conn, symbol)
            if quantity > qty_held:
                raise ValueError(f"Cannot sell {quantity}; only {qty_held} shares of {symbol} are held")
        cur = conn.execute(
            "INSERT INTO portfolio_trades(symbol, side, quantity, price, fees, trade_date) VALUES(?,?,?,?,?,?)",
            (symbol, side, int(quantity), float(price), float(fees), trade_date),
        )
        return cur.lastrowid


def _ensure_schema(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS portfolio_trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        side TEXT NOT NULL CHECK(side IN ('BUY','SELL')),
        quantity INTEGER NOT NULL CHECK(quantity > 0),
        price REAL NOT NULL CHECK(price > 0),
        fees REAL NOT NULL DEFAULT 0 CHECK(fees >= 0),
        trade_date TEXT NOT NULL
    )""")


def _quantity_held(conn, symbol):
    _ensure_schema(conn)
    rows = conn.execute(
        "SELECT side, SUM(quantity) FROM portfolio_trades WHERE symbol=? GROUP BY side", (symbol,)
    ).fetchall()
    totals = {side: qty for side, qty in rows}
    return int(totals.get("BUY", 0) - totals.get("SELL", 0))


def get_portfolio(db_path=None):
    """Return current holdings, realised P&L and cached-price unrealised P&L."""
    from bharattrade.storage import load_history

    with _connect(db_path) as conn:
        _ensure_schema(conn)
        symbols = [row[0] for row in conn.execute(
            "SELECT DISTINCT symbol FROM portfolio_trades ORDER BY symbol"
        ).fetchall()]
        all_rows = conn.execute(
            "SELECT symbol, side, quantity, price, fees, trade_date, id "
            "FROM portfolio_trades ORDER BY trade_date, id"
        ).fetchall()

    by_symbol = {}
    for symbol, side, qty, price, fees, trade_date, trade_id in all_rows:
        state = by_symbol.setdefault(symbol, {"quantity": 0, "cost": 0.0, "realised": 0.0})
        if side == "BUY":
            state["quantity"] += qty
            state["cost"] += qty * price + fees
        else:
            if qty > state["quantity"]:
                raise ValueError(f"Ledger inconsistency: sells exceed buys for {symbol}")
            avg_cost = state["cost"] / state["quantity"] if state["quantity"] else 0.0
            state["realised"] += qty * (price - avg_cost) - fees
            state["cost"] -= qty * avg_cost
            state["quantity"] -= qty
            if state["quantity"] == 0:
                state["cost"] = 0.0

    result = []
    for symbol in symbols:
        state = by_symbol[symbol]
        qty = state["quantity"]
        avg_cost = state["cost"] / qty if qty else 0.0
        last_price = None
        try:
            candles = load_history(symbol, db_path=db_path)
            if not candles.empty:
                last_price = float(candles.iloc[-1]["Close"])
        except Exception:
            last_price = None
        market_value = qty * last_price if last_price is not None else None
        unrealised = market_value - state["cost"] if market_value is not None else None
        result.append({
            "symbol": symbol, "quantity": qty, "average_cost": avg_cost,
            "invested": state["cost"], "last_price": last_price,
            "market_value": market_value, "unrealised_pnl": unrealised,
            "realised_pnl": state["realised"],
        })
    return [item for item in result if item["quantity"] > 0 or item["realised_pnl"] != 0]


def get_trade_history(db_path=None):
    with _connect(db_path) as conn:
        _ensure_schema(conn)
        rows = conn.execute(
            "SELECT id, trade_date, symbol, side, quantity, price, fees "
            "FROM portfolio_trades ORDER BY trade_date, id"
        ).fetchall()
    return [
        {"id": r[0], "date": r[1], "symbol": r[2], "side": r[3],
         "quantity": r[4], "price": r[5], "fees": r[6]}
        for r in rows
    ]
