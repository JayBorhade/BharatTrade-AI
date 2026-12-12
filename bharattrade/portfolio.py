"""Local transaction ledger and holdings calculations for paper/research tracking."""
from __future__ import annotations

import math
from datetime import date

from bharattrade.data_provider import normalize_symbol
from bharattrade.storage import _connect


def record_trade(symbol, side, quantity, price, trade_date=None, fees=0.0,
                 db_path=None, exchange="NSE"):
    """Record a transaction using a canonical exchange ticker."""
    ticker = normalize_symbol(str(symbol), exchange)
    side = str(side).strip().upper()
    if side not in {"BUY", "SELL"}:
        raise ValueError("Side must be BUY or SELL")

    if isinstance(quantity, bool):
        raise ValueError("Quantity must be a positive whole number")
    try:
        numeric_quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValueError("Quantity must be a positive whole number") from None
    if not math.isfinite(numeric_quantity) or not numeric_quantity.is_integer() or numeric_quantity <= 0:
        raise ValueError("Quantity must be a positive whole number")
    quantity = int(numeric_quantity)

    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValueError("Price must be a finite number greater than zero") from None
    if not math.isfinite(price) or price <= 0:
        raise ValueError("Price must be a finite number greater than zero")

    try:
        fees = float(fees)
    except (TypeError, ValueError):
        raise ValueError("Fees must be a finite non-negative number") from None
    if not math.isfinite(fees) or fees < 0:
        raise ValueError("Fees must be a finite non-negative number")

    trade_date = str(trade_date or date.today().isoformat())
    try:
        date.fromisoformat(trade_date)
    except ValueError as exc:
        raise ValueError("Trade date must use YYYY-MM-DD") from exc

    with _connect(db_path) as conn:
        _ensure_schema(conn)
        if side == "SELL":
            qty_held = _quantity_held(conn, ticker)
            if quantity > qty_held:
                raise ValueError(f"Cannot sell {quantity}; only {qty_held} shares of {ticker} are held")
        cur = conn.execute(
            "INSERT INTO portfolio_trades(symbol, side, quantity, price, fees, trade_date) VALUES(?,?,?,?,?,?)",
            (ticker, side, quantity, price, fees, trade_date),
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



def record_dividend(symbol, amount_per_share, shares, payment_date=None,
                    tax_withheld=0.0, db_path=None, exchange="NSE"):
    """Record a cash dividend received; this does not alter share quantity."""
    ticker = normalize_symbol(str(symbol), exchange)
    if isinstance(shares, bool):
        raise ValueError("Shares must be a positive whole number")
    try:
        numeric_shares = float(shares)
    except (TypeError, ValueError):
        raise ValueError("Shares must be a positive whole number") from None
    if not math.isfinite(numeric_shares) or not numeric_shares.is_integer() or numeric_shares <= 0:
        raise ValueError("Shares must be a positive whole number")
    shares = int(numeric_shares)

    try:
        amount_per_share = float(amount_per_share)
    except (TypeError, ValueError):
        raise ValueError("Dividend per share must be a finite number greater than zero") from None
    if not math.isfinite(amount_per_share) or amount_per_share <= 0:
        raise ValueError("Dividend per share must be a finite number greater than zero")

    try:
        tax_withheld = float(tax_withheld)
    except (TypeError, ValueError):
        raise ValueError("Tax withheld must be a finite non-negative number") from None
    gross = amount_per_share * shares
    if not math.isfinite(tax_withheld) or tax_withheld < 0 or tax_withheld > gross:
        raise ValueError("Tax withheld must be between zero and the gross dividend")

    payment_date = str(payment_date or date.today().isoformat())
    try:
        date.fromisoformat(payment_date)
    except ValueError as exc:
        raise ValueError("Payment date must use YYYY-MM-DD") from exc

    with _connect(db_path) as conn:
        _ensure_dividend_schema(conn)
        cur = conn.execute(
            "INSERT INTO portfolio_dividends(symbol, amount_per_share, shares, tax_withheld, payment_date) "
            "VALUES(?,?,?,?,?)",
            (ticker, amount_per_share, shares, tax_withheld, payment_date),
        )
        return cur.lastrowid


def _ensure_dividend_schema(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS portfolio_dividends (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        amount_per_share REAL NOT NULL CHECK(amount_per_share > 0),
        shares INTEGER NOT NULL CHECK(shares > 0),
        tax_withheld REAL NOT NULL DEFAULT 0 CHECK(tax_withheld >= 0),
        payment_date TEXT NOT NULL
    )""")


def get_dividend_history(db_path=None):
    with _connect(db_path) as conn:
        _ensure_dividend_schema(conn)
        rows = conn.execute(
            "SELECT id, payment_date, symbol, amount_per_share, shares, "
            "amount_per_share * shares, tax_withheld "
            "FROM portfolio_dividends ORDER BY payment_date, id"
        ).fetchall()
    return [
        {"id": r[0], "date": r[1], "symbol": r[2], "amount_per_share": r[3],
         "shares": r[4], "gross": r[5], "tax_withheld": r[6], "net": r[5] - r[6]}
        for r in rows
    ]


def get_dividend_summary(db_path=None):
    """Return cash dividends grouped by calendar year and symbol."""
    rows = get_dividend_history(db_path)
    grouped = {}
    for row in rows:
        key = (row["date"][:4], row["symbol"])
        item = grouped.setdefault(key, {"year": key[0], "symbol": key[1],
                                        "gross": 0.0, "tax_withheld": 0.0, "net": 0.0})
        item["gross"] += row["gross"]
        item["tax_withheld"] += row["tax_withheld"]
        item["net"] += row["net"]
    return list(grouped.values())


def get_portfolio_insights(db_path=None):
    """Return deterministic, ledger-based per-symbol performance observations.

    Open-position returns require locally cached closes. Dividend cash is attributed
    to the recorded ticker, but is not treated as a yield because ex-date eligibility
    and historical invested capital are not modelled.
    """
    holdings = get_portfolio(db_path)
    dividends = get_dividend_history(db_path)
    by_symbol = {}

    for holding in holdings:
        by_symbol[holding["symbol"]] = {
            "symbol": holding["symbol"],
            "quantity": holding["quantity"],
            "invested": holding["invested"],
            "last_price": holding["last_price"],
            "market_value": holding["market_value"],
            "unrealised_pnl": holding["unrealised_pnl"],
            "unrealised_return_pct": (
                holding["unrealised_pnl"] / holding["invested"] * 100.0
                if holding["unrealised_pnl"] is not None and holding["invested"] > 0
                else None
            ),
            "realised_pnl": holding["realised_pnl"],
            "dividend_gross": 0.0,
            "dividend_tax": 0.0,
            "dividend_net": 0.0,
        }

    for dividend in dividends:
        item = by_symbol.setdefault(dividend["symbol"], {
            "symbol": dividend["symbol"], "quantity": 0, "invested": 0.0,
            "last_price": None, "market_value": None, "unrealised_pnl": None,
            "unrealised_return_pct": None, "realised_pnl": 0.0,
            "dividend_gross": 0.0, "dividend_tax": 0.0, "dividend_net": 0.0,
        })
        item["dividend_gross"] += dividend["gross"]
        item["dividend_tax"] += dividend["tax_withheld"]
        item["dividend_net"] += dividend["net"]

    symbols = sorted(by_symbol.values(), key=lambda item: item["symbol"])
    priced_open = [
        item for item in symbols
        if item["quantity"] > 0 and item["unrealised_return_pct"] is not None
    ]
    dividend_symbols = [item for item in symbols if item["dividend_net"] > 0]
    allocations = [
        item for item in priced_open if item["market_value"] is not None
    ]
    total_market_value = sum(item["market_value"] for item in allocations)
    largest_allocation = max(allocations, key=lambda item: item["market_value"], default=None)
    strongest = max(priced_open, key=lambda item: item["unrealised_return_pct"], default=None)
    weakest = min(priced_open, key=lambda item: item["unrealised_return_pct"], default=None)
    dividend_leader = max(dividend_symbols, key=lambda item: item["dividend_net"], default=None)

    for item in symbols:
        item["allocation_pct"] = (
            item["market_value"] / total_market_value * 100.0
            if item["market_value"] is not None and total_market_value > 0
            else None
        )

    observations = []
    unpriced = sum(1 for item in symbols if item["quantity"] > 0 and item["market_value"] is None)
    if not symbols:
        observations.append("No portfolio transactions or dividend records are available yet.")
    if unpriced:
        observations.append(
            f"{unpriced} open position(s) lack cached closing prices; return and allocation analysis is incomplete."
        )
    if largest_allocation and total_market_value > 0:
        weight = largest_allocation["market_value"] / total_market_value * 100.0
        if weight >= 40.0:
            observations.append(
                f"{largest_allocation['symbol']} represents {weight:.1f}% of priced holdings; concentration is high."
            )
    if weakest and weakest["unrealised_return_pct"] < 0:
        observations.append(
            f"{weakest['symbol']} has the weakest cached open-position return ({weakest['unrealised_return_pct']:.2f}%)."
        )
    if strongest and strongest["unrealised_return_pct"] > 0:
        observations.append(
            f"{strongest['symbol']} has the strongest cached open-position return ({strongest['unrealised_return_pct']:.2f}%)."
        )
    if not observations:
        observations.append("No threshold-based portfolio observations were triggered.")

    return {
        "summary": {
            "tracked_symbols": len(symbols),
            "open_positions": sum(1 for item in symbols if item["quantity"] > 0),
            "priced_open_positions": len(priced_open),
            "unpriced_open_positions": unpriced,
            "net_dividends": sum(item["dividend_net"] for item in symbols),
        },
        "symbols": symbols,
        "leaders": {
            "strongest_open_return": strongest,
            "weakest_open_return": weakest,
            "largest_allocation": largest_allocation,
            "dividend_leader": dividend_leader,
        },
        "observations": observations,
    }


def get_portfolio_analytics(db_path=None):
    """Return portfolio-level performance, allocation and trade statistics.

    Market values use the latest locally cached daily close. No live prices are fetched.
    Realised trade outcomes use the same weighted-average-cost method as get_portfolio.
    """
    holdings = get_portfolio(db_path)
    dividends = get_dividend_history(db_path)

    priced = [item for item in holdings if item["market_value"] is not None]
    priced_value = sum(item["market_value"] for item in priced)
    open_cost = sum(item["invested"] for item in holdings)
    unrealised = sum(item["unrealised_pnl"] for item in priced)
    unpriced_count = sum(1 for item in holdings if item["market_value"] is None)
    realised = sum(item["realised_pnl"] for item in holdings)
    dividend_gross = sum(item["gross"] for item in dividends)
    dividend_tax = sum(item["tax_withheld"] for item in dividends)
    dividend_net = dividend_gross - dividend_tax

    allocations = []
    for item in sorted(priced, key=lambda row: row["market_value"], reverse=True):
        allocations.append({
            "symbol": item["symbol"],
            "market_value": item["market_value"],
            "allocation_pct": (item["market_value"] / priced_value * 100.0) if priced_value else 0.0,
            "unrealised_pnl": item["unrealised_pnl"],
        })

    with _connect(db_path) as conn:
        _ensure_schema(conn)
        trades = conn.execute(
            "SELECT symbol, side, quantity, price, fees FROM portfolio_trades ORDER BY trade_date, id"
        ).fetchall()

    states = {}
    sell_count = wins = losses = breakeven = 0
    realised_from_sells = 0.0
    gross_profit = gross_loss = 0.0
    for symbol, side, quantity, price, fees in trades:
        state = states.setdefault(symbol, {"quantity": 0, "cost": 0.0})
        if side == "BUY":
            state["quantity"] += quantity
            state["cost"] += quantity * price + fees
            continue
        if quantity > state["quantity"]:
            raise ValueError(f"Ledger inconsistency: sells exceed buys for {symbol}")
        average_cost = state["cost"] / state["quantity"] if state["quantity"] else 0.0
        outcome = quantity * (price - average_cost) - fees
        sell_count += 1
        realised_from_sells += outcome
        if outcome > 0:
            wins += 1
            gross_profit += outcome
        elif outcome < 0:
            losses += 1
            gross_loss += abs(outcome)
        else:
            breakeven += 1
        state["quantity"] -= quantity
        state["cost"] -= quantity * average_cost
        if state["quantity"] == 0:
            state["cost"] = 0.0

    return {
        "summary": {
            "open_positions": len(holdings),
            "priced_positions": len(priced),
            "unpriced_positions": unpriced_count,
            "open_cost": open_cost,
            "market_value": priced_value,
            "unrealised_pnl": unrealised,
            "realised_pnl": realised,
            "dividend_gross": dividend_gross,
            "dividend_tax": dividend_tax,
            "dividend_net": dividend_net,
            "combined_pnl": realised + unrealised + dividend_net,
        },
        "allocations": allocations,
        "trading": {
            "buy_sell_records": len(trades),
            "sell_records": sell_count,
            "winning_sells": wins,
            "losing_sells": losses,
            "breakeven_sells": breakeven,
            "win_rate_pct": (wins / sell_count * 100.0) if sell_count else None,
            "average_realised_per_sell": (realised_from_sells / sell_count) if sell_count else None,
            "profit_factor": (gross_profit / gross_loss) if gross_loss else (None if gross_profit == 0 else float("inf")),
        },
    }
