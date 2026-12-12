# BharatTrade AI

A personal Indian-market trading research and paper-trading toolkit inspired by [day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill).

## Current status

Scanner v1 is available for daily NSE/BSE equity research using Yahoo Finance data.

## Scanner features

- NSE (.NS) and BSE (.BO) ticker normalization
- Daily historical OHLCV data
- RSI (14), EMA (20/50), MACD and 20-day relative volume
- Transparent bullish / neutral / bearish scoring with reasons
- Per-symbol error handling so one unavailable ticker does not stop the scan

Example:

```powershell
python -m bharattrade scan --symbols RELIANCE,TCS,INFY
python -m bharattrade scan --exchange BSE --symbols RELIANCE,TCS
```

Yahoo Finance data may be delayed, incomplete, revised or unavailable for some symbols. The scanner uses daily candles and is intended for research and paper trading, not live intraday execution.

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
python -m unittest discover -s tests -v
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
