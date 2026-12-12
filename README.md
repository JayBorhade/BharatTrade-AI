# BharatTrade AI

A personal Indian-market trading research and paper-trading toolkit inspired by [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill).

## Status

Initial scaffold. Indian-market adaptation is in progress.

## Goals

- NSE/BSE stock scanning and watchlists
- Technical setup detection (breakouts, opening-range, moving-average reclaim)
- Trade planning with entry, stop-loss, target and INR position sizing
- Risk checks and daily loss limits
- Historical backtesting and paper trading
- Trade journal and performance summaries
- Optional broker-data integration later

## Safety

Paper trading and research only by default. No live order placement is implemented. Signals are not guarantees or investment advice. Validate data quality, transaction costs, slippage and exchange rules before relying on results.

## Windows setup

Requires Python 3.10+ and Git.

```powershell
git clone https://github.com/JayBorhade/BharatTrade-AI.git
cd BharatTrade-AI
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .
python -m bharattrade status
```

If activation is blocked in PowerShell:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Layout

```text
bharattrade/       Core application package
config/            Safe default settings
data/              Local data (ignored by Git)
tests/             Offline tests
docs/              Design and adaptation notes
```

## Attribution

This project takes architectural inspiration from the MIT-licensed [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill). US-market-specific modules are not copied wholesale; BharatTrade AI is being built as an India-focused adaptation. See `THIRD_PARTY_NOTICES.md`.
