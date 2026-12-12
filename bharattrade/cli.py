"""Command-line interface for BharatTrade AI."""
from __future__ import annotations
import argparse
from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def show_status():
    now = datetime.now(IST)
    print("BharatTrade AI | India configuration")
    print(f"Local time: {now:%Y-%m-%d %H:%M:%S %Z}")
    print("Market: NSE/BSE cash equities")
    print("Normal session: 09:15-15:30 IST (holidays/special sessions apply)")
    print("Execution: PAPER / NO LIVE ORDERS")
    print("Data: local SQLite cache + CSV import + optional Yahoo research adapter")


def run_scan(symbols, exchange, provider="auto", refresh=False):
    from bharattrade.scanner import scan_watchlist
    tickers = [item.strip().upper() for item in symbols.split(",") if item.strip()]
    if not tickers:
        raise SystemExit("Provide at least one ticker, e.g. RELIANCE,TCS,INFY")
    results = scan_watchlist(tickers, exchange=exchange, provider=provider, refresh=refresh)
    print(f"\nBharatTrade AI Scanner | {exchange} | Daily candles | Provider: {provider}")
    print("Research only: data may be delayed, incomplete or revised.\n")
    print(f"{'SYMBOL':<14} {'SIGNAL':<10} {'SCORE':>5} {'CLOSE':>12} {'RSI':>7} {'VOL x':>7}")
    print("-" * 62)
    for item in results:
        if item["signal"] == "ERROR":
            print(f"{item['symbol']:<14} {'ERROR':<10} {'-':>5} {'-':>12} {'-':>7} {'-':>7}")
            print(f"  {item['error']}")
            continue
        print(f"{item['symbol']:<14} {item['signal']:<10} {item['score']:>5} "
              f"{item['close']:>12.2f} {item['rsi14']:>7.1f} {item['volume_ratio']:>7.2f}")
        print("  " + "; ".join(item["reasons"]))
    print("\nSignals are technical observations, not buy/sell recommendations.")


def run_csv_import(file_path, symbol, exchange):
    from bharattrade.data_provider import import_csv_history
    count = import_csv_history(file_path, symbol, exchange)
    print(f"Imported {count} candles for {symbol.upper()} ({exchange}) into the local SQLite cache.")


def run_portfolio_add(symbol, side, quantity, price, fees, trade_date, exchange="NSE"):
    from bharattrade.portfolio import record_trade
    trade_id = record_trade(symbol, side, quantity, price, trade_date, fees, exchange=exchange)
    suffix = ".BO" if exchange == "BSE" and "." not in symbol else (".NS" if "." not in symbol else "")
    print(f"Recorded {side} {quantity} {symbol.upper()}{suffix} at ₹{price:.2f} (trade #{trade_id}).")


def run_portfolio_show():
    from bharattrade.portfolio import get_portfolio
    holdings = get_portfolio()
    print("\nBharatTrade AI Portfolio | INR | Local ledger")
    if not holdings:
        print("No open holdings yet. Add a BUY trade to get started.")
        return
    print(f"{'SYMBOL':<12} {'QTY':>6} {'AVG COST':>12} {'LAST':>12} {'VALUE':>13} {'UNREAL P&L':>13} {'REALISED':>12}")
    print("-" * 86)
    for h in holdings:
        last = f"{h['last_price']:.2f}" if h["last_price"] is not None else "N/A"
        value = f"{h['market_value']:.2f}" if h["market_value"] is not None else "N/A"
        unreal = f"{h['unrealised_pnl']:.2f}" if h["unrealised_pnl"] is not None else "N/A"
        print(f"{h['symbol']:<12} {h['quantity']:>6} {h['average_cost']:>12.2f} "
              f"{last:>12} {value:>13} {unreal:>13} {h['realised_pnl']:>12.2f}")
    print("\nLast price comes from your local candle cache, not a live quote.")
    print("P&L excludes taxes and statutory charges unless you enter them as fees.")


def run_portfolio_dividend_add(symbol, amount_per_share, shares, payment_date, tax_withheld, exchange):
    from bharattrade.portfolio import record_dividend
    dividend_id = record_dividend(symbol, amount_per_share, shares, payment_date,
                                  tax_withheld, exchange=exchange)
    gross = amount_per_share * shares
    print(f"Recorded dividend for {symbol.upper()}: gross ₹{gross:.2f}, "
          f"net ₹{gross - tax_withheld:.2f} (record #{dividend_id}).")


def run_portfolio_dividends():
    from bharattrade.portfolio import get_dividend_history, get_dividend_summary
    rows = get_dividend_history()
    print("\nPortfolio cash dividends | Local ledger")
    if not rows:
        print("No dividends recorded.")
        return
    print(f"{'DATE':<12} {'SYMBOL':<12} {'SHARES':>8} {'PER SHARE':>12} {'GROSS':>12} {'TAX':>10} {'NET':>12}")
    print("-" * 82)
    for item in rows:
        print(f"{item['date']:<12} {item['symbol']:<12} {item['shares']:>8} "
              f"{item['amount_per_share']:>12.2f} {item['gross']:>12.2f} "
              f"{item['tax_withheld']:>10.2f} {item['net']:>12.2f}")
    summaries = get_dividend_summary()
    gross_total = sum(item["gross"] for item in summaries)
    tax_total = sum(item["tax_withheld"] for item in summaries)
    print("-" * 82)
    print(f"TOTAL CASH DIVIDENDS: gross ₹{gross_total:.2f} | tax ₹{tax_total:.2f} | net ₹{gross_total-tax_total:.2f}")



def run_portfolio_analytics():
    from bharattrade.portfolio import get_portfolio_analytics
    report = get_portfolio_analytics()
    summary = report["summary"]
    trading = report["trading"]

    print("\nBharatTrade AI | Portfolio Analytics")
    print("Local ledger + latest locally cached daily closes (not live prices)")
    print("-" * 58)
    print(f"Open positions:             {summary['open_positions']}")
    print(f"Positions with cached px:   {summary['priced_positions']}")
    print(f"Positions without cached px:{summary['unpriced_positions']:>8}")
    print(f"Open cost basis:            ₹{summary['open_cost']:,.2f}")
    print(f"Cached market value:        ₹{summary['market_value']:,.2f}")
    print(f"Unrealised P&L:             ₹{summary['unrealised_pnl']:,.2f}")
    print(f"Realised P&L:               ₹{summary['realised_pnl']:,.2f}")
    print(f"Net dividends:              ₹{summary['dividend_net']:,.2f}")
    print(f"Combined P&L incl. dividends:₹{summary['combined_pnl']:,.2f}")

    print("\nAllocation by cached market value")
    if not report["allocations"]:
        print("No holdings have cached closing prices yet.")
    else:
        print(f"{'SYMBOL':<14} {'VALUE':>14} {'WEIGHT':>10} {'UNREAL P&L':>14}")
        print("-" * 56)
        for item in report["allocations"]:
            print(f"{item['symbol']:<14} ₹{item['market_value']:>12,.2f} "
                  f"{item['allocation_pct']:>9.2f}% ₹{item['unrealised_pnl']:>12,.2f}")

    print("\nTrading statistics (each SELL record is one exit observation)")
    win_rate = f"{trading['win_rate_pct']:.1f}%" if trading["win_rate_pct"] is not None else "N/A"
    avg = f"₹{trading['average_realised_per_sell']:,.2f}" if trading["average_realised_per_sell"] is not None else "N/A"
    factor = trading["profit_factor"]
    factor_text = "∞" if factor == float("inf") else (f"{factor:.2f}" if factor is not None else "N/A")
    print(f"BUY/SELL records: {trading['buy_sell_records']} | SELL records: {trading['sell_records']}")
    print(f"Winning / losing / breakeven sells: {trading['winning_sells']} / "
          f"{trading['losing_sells']} / {trading['breakeven_sells']}")
    print(f"Win rate: {win_rate} | Avg realised per sell: {avg} | Profit factor: {factor_text}")
    if summary["unpriced_positions"]:
        print("\nNote: Combined P&L excludes unrealised P&L for positions without cached prices.")
    print("Trading statistics are ledger estimates, not tax or broker statements.")


def run_portfolio_insights():
    from bharattrade.portfolio import get_portfolio_insights
    report = get_portfolio_insights()
    summary = report["summary"]
    leaders = report["leaders"]

    print("\\nBharatTrade AI | Portfolio Insights")
    print("Per-symbol observations from your local ledger and cached daily closes")
    print("-" * 66)
    print(f"Tracked symbols: {summary['tracked_symbols']} | Open positions: {summary['open_positions']}")
    print(f"Priced / unpriced open positions: {summary['priced_open_positions']} / "
          f"{summary['unpriced_open_positions']}")
    print(f"Recorded net dividends: ₹{summary['net_dividends']:,.2f}")

    def label(item, value_key, formatter):
        if item is None:
            return "N/A"
        return f"{item['symbol']} ({formatter(item[value_key])})"

    print("\\nPerformance leaders (open positions only)")
    print("Strongest cached return: " + label(
        leaders["strongest_open_return"], "unrealised_return_pct", lambda value: f"{value:.2f}%"))
    print("Weakest cached return:   " + label(
        leaders["weakest_open_return"], "unrealised_return_pct", lambda value: f"{value:.2f}%"))
    print("Largest allocation:      " + label(
        leaders["largest_allocation"], "allocation_pct", lambda value: f"{value:.2f}%"))
    print("Most net dividends:      " + label(
        leaders["dividend_leader"], "dividend_net", lambda value: f"₹{value:,.2f}"))

    if report["symbols"]:
        print("\\nPer-symbol breakdown")
        print(f"{'SYMBOL':<12} {'QTY':>6} {'UNREAL %':>10} {'REALISED':>12} "
              f"{'DIVIDENDS':>12} {'WEIGHT':>9}")
        print("-" * 66)
        for item in report["symbols"]:
            ret = f"{item['unrealised_return_pct']:.2f}" if item["unrealised_return_pct"] is not None else "N/A"
            weight = f"{item['allocation_pct']:.2f}%" if item["allocation_pct"] is not None else "N/A"
            print(f"{item['symbol']:<12} {item['quantity']:>6} {ret:>10} "
                  f"{item['realised_pnl']:>12,.2f} {item['dividend_net']:>12,.2f} {weight:>9}")

    print("\\nObservations")
    for note in report["observations"]:
        print(f"- {note}")
    print("These are descriptive observations, not buy/sell recommendations.")


def run_portfolio_history():
    from bharattrade.portfolio import get_trade_history
    rows = get_trade_history()
    print("\nPortfolio trade history")
    if not rows:
        print("No trades recorded.")
        return
    print(f"{'DATE':<12} {'SYMBOL':<12} {'SIDE':<6} {'QTY':>6} {'PRICE':>12} {'FEES':>10}")
    print("-" * 62)
    for trade in rows:
        print(f"{trade['date']:<12} {trade['symbol']:<12} {trade['side']:<6} "
              f"{trade['quantity']:>6} {trade['price']:>12.2f} {trade['fees']:>10.2f}")


def main():
    parser = argparse.ArgumentParser(description="BharatTrade AI - Indian market research toolkit")
    parser.add_argument("--version", action="version", version="BharatTrade AI 0.7.0")
    subs = parser.add_subparsers(dest="command")
    subs.add_parser("status", help="Show configuration and execution mode")
    scan = subs.add_parser("scan", help="Scan comma-separated NSE/BSE tickers")
    scan.add_argument("--symbols", required=True, help="Example: RELIANCE,TCS,INFY")
    scan.add_argument("--exchange", choices=("NSE", "BSE"), default="NSE")
    scan.add_argument("--provider", choices=("auto", "cache", "yahoo"), default="auto",
                      help="auto uses local cache first; cache is offline-only; yahoo fetches fresh data")
    scan.add_argument("--refresh", action="store_true", help="Force a fresh Yahoo request and update cache")
    imp = subs.add_parser("import-csv", help="Import OHLCV candles from a CSV file")
    imp.add_argument("--file", required=True, help="CSV with Date,Open,High,Low,Close,Volume")
    imp.add_argument("--symbol", required=True, help="Ticker without exchange suffix, e.g. TCS")
    imp.add_argument("--exchange", choices=("NSE", "BSE"), default="NSE")

    portfolio = subs.add_parser("portfolio", help="Track paper trades and portfolio P&L")
    portfolio_sub = portfolio.add_subparsers(dest="portfolio_command", required=True)
    add = portfolio_sub.add_parser("add", help="Record a BUY or SELL transaction")
    add.add_argument("--symbol", required=True, help="Ticker, e.g. TCS or TCS.NS")
    add.add_argument("--side", required=True, choices=("BUY", "SELL"))
    add.add_argument("--quantity", required=True, type=int)
    add.add_argument("--price", required=True, type=float, help="Execution price in INR")
    add.add_argument("--fees", type=float, default=0.0, help="Brokerage/charges in INR")
    add.add_argument("--date", dest="trade_date", help="Trade date YYYY-MM-DD (defaults to today)")
    add.add_argument("--exchange", choices=("NSE", "BSE"), default="NSE",
                     help="Used when the symbol has no .NS or .BO suffix (default: NSE)")
    portfolio_sub.add_parser("show", help="Show current holdings and P&L")
    portfolio_sub.add_parser("history", help="Show recorded transactions")
    dividend = portfolio_sub.add_parser("dividend", help="Record a cash dividend received")
    dividend_sub = dividend.add_subparsers(dest="dividend_command", required=True)
    div_add = dividend_sub.add_parser("add", help="Add a dividend payment to the local ledger")
    div_add.add_argument("--symbol", required=True, help="Ticker, e.g. ITC")
    div_add.add_argument("--per-share", required=True, type=float, dest="amount_per_share")
    div_add.add_argument("--shares", required=True, type=int)
    div_add.add_argument("--date", dest="payment_date", help="Payment date YYYY-MM-DD (defaults to today)")
    div_add.add_argument("--tax", type=float, default=0.0, dest="tax_withheld",
                         help="Tax withheld in INR, if applicable")
    div_add.add_argument("--exchange", choices=("NSE", "BSE"), default="NSE")
    portfolio_sub.add_parser("dividends", help="Show dividend payment history and totals")
    portfolio_sub.add_parser("analytics", help="Show allocation, performance and trading statistics")
    portfolio_sub.add_parser("insights", help="Show per-symbol performance observations")

    args = parser.parse_args()
    if args.command in (None, "status"):
        show_status()
    elif args.command == "scan":
        run_scan(args.symbols, args.exchange, args.provider, args.refresh)
    elif args.command == "import-csv":
        run_csv_import(args.file, args.symbol, args.exchange)
    elif args.command == "portfolio":
        if args.portfolio_command == "add":
            run_portfolio_add(args.symbol, args.side, args.quantity, args.price, args.fees,
                              args.trade_date, args.exchange)
        elif args.portfolio_command == "show":
            run_portfolio_show()
        elif args.portfolio_command == "history":
            run_portfolio_history()
        elif args.portfolio_command == "dividend" and args.dividend_command == "add":
            run_portfolio_dividend_add(args.symbol, args.amount_per_share, args.shares,
                                       args.payment_date, args.tax_withheld, args.exchange)
        elif args.portfolio_command == "dividends":
            run_portfolio_dividends()
        elif args.portfolio_command == "analytics":
            run_portfolio_analytics()
        elif args.portfolio_command == "insights":
            run_portfolio_insights()


if __name__ == "__main__":
    main()
