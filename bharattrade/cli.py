"""Command-line interface for BharatTrade AI."""
from __future__ import annotations

import argparse
from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def show_status() -> None:
    now = datetime.now(IST)
    print("BharatTrade AI | India configuration")
    print(f"Local time: {now:%Y-%m-%d %H:%M:%S %Z}")
    print("Market: NSE/BSE cash equities")
    print("Normal session: 09:15-15:30 IST (holidays/special sessions apply)")
    print("Execution: PAPER / NO LIVE ORDERS")
    print("Status: scanner v1 available; Yahoo Finance research data provider")


def run_scan(symbols: str, exchange: str) -> None:
    from bharattrade.scanner import scan_watchlist

    tickers = [item.strip().upper() for item in symbols.split(",") if item.strip()]
    if not tickers:
        raise SystemExit("Provide at least one ticker, e.g. RELIANCE,TCS,INFY")
    results = scan_watchlist(tickers, exchange=exchange)
    print(f"\nBharatTrade AI Scanner | {exchange} | Daily candles")
    print("Research only: Yahoo Finance data may be delayed or incomplete.\n")
    print(f"{'SYMBOL':<14} {'SIGNAL':<10} {'SCORE':>5} {'CLOSE':>12} {'RSI':>7} {'VOL x':>7}")
    print("-" * 62)
    for item in results:
        if item["signal"] == "ERROR":
            print(f"{item['symbol']:<14} {'ERROR':<10} {'-':>5} {'-':>12} {'-':>7} {'-':>7}")
            print(f"  {item['error']}")
            continue
        print(
            f"{item['symbol']:<14} {item['signal']:<10} {item['score']:>5} "
            f"{item['close']:>12.2f} {item['rsi14']:>7.1f} {item['volume_ratio']:>7.2f}"
        )
        print("  " + "; ".join(item["reasons"]))
    print("\nSignals are technical observations, not buy/sell recommendations.")


def main() -> None:
    parser = argparse.ArgumentParser(description="BharatTrade AI - Indian market research toolkit")
    parser.add_argument("--version", action="version", version="BharatTrade AI 0.2.0")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("status", help="Show configuration and execution mode")
    scan_parser = subparsers.add_parser("scan", help="Scan comma-separated NSE/BSE tickers")
    scan_parser.add_argument("--symbols", required=True, help="Example: RELIANCE,TCS,INFY")
    scan_parser.add_argument("--exchange", choices=("NSE", "BSE"), default="NSE")

    args = parser.parse_args()
    if args.command in (None, "status"):
        show_status()
    elif args.command == "scan":
        run_scan(args.symbols, args.exchange)


if __name__ == "__main__":
    main()
