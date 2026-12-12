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

def main():
    parser = argparse.ArgumentParser(description="BharatTrade AI - Indian market research toolkit")
    parser.add_argument("--version", action="version", version="BharatTrade AI 0.3.0")
    subs = parser.add_subparsers(dest="command")
    subs.add_parser("status", help="Show configuration and execution mode")
    scan = subs.add_parser("scan", help="Scan comma-separated NSE/BSE tickers")
    scan.add_argument("--symbols", required=True, help="Example: RELIANCE,TCS,INFY")
    scan.add_argument("--exchange", choices=("NSE","BSE"), default="NSE")
    scan.add_argument("--provider", choices=("auto","cache","yahoo"), default="auto",
                      help="auto uses local cache first; cache is offline-only; yahoo fetches fresh data")
    scan.add_argument("--refresh", action="store_true", help="Force a fresh Yahoo request and update cache")
    imp = subs.add_parser("import-csv", help="Import OHLCV candles from a CSV file")
    imp.add_argument("--file", required=True, help="CSV with Date,Open,High,Low,Close,Volume")
    imp.add_argument("--symbol", required=True, help="Ticker without exchange suffix, e.g. TCS")
    imp.add_argument("--exchange", choices=("NSE","BSE"), default="NSE")
    args = parser.parse_args()
    if args.command in (None, "status"):
        show_status()
    elif args.command == "scan":
        run_scan(args.symbols, args.exchange, args.provider, args.refresh)
    elif args.command == "import-csv":
        run_csv_import(args.file, args.symbol, args.exchange)

if __name__ == "__main__":
    main()
