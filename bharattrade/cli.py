"""Command-line entry point for BharatTrade AI."""
from __future__ import annotations

import argparse
from datetime import datetime
from zoneinfo import ZoneInfo


def main() -> None:
    parser = argparse.ArgumentParser(description="BharatTrade AI - paper-trading research toolkit")
    parser.add_argument("--version", action="version", version="BharatTrade AI 0.1.0")
    parser.add_argument("command", nargs="?", choices=["status"], default="status")
    parser.parse_args()
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    print("BharatTrade AI | India configuration")
    print(f"Local time: {now:%Y-%m-%d %H:%M:%S %Z}")
    print("Market: NSE/BSE cash equities")
    print("Normal session: 09:15-15:30 IST (holidays/special sessions apply)")
    print("Execution: PAPER / NO LIVE ORDERS")
    print("Status: scaffold ready; data provider and scanner adaptation pending")


if __name__ == "__main__":
    main()
