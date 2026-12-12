# BharatTrade AI

A local-first Indian-market trading research and paper-trading toolkit inspired by the upstream day-trader-skill project.

## Current status — Data Infrastructure v2

The project runs locally on your computer. It does not require a VPS, public server, static IP, broker account or paid API for its current features. No live order placement is implemented.

### Data options

- Local SQLite cache: historical OHLCV candles are stored in data/market_data.sqlite3 (ignored by Git).
- CSV import: import historical OHLCV files and scan them offline.
- Yahoo adapter: optional research-only fetch. Yahoo may delay, revise, restrict or rate-limit requests. HTTP 429 is detected and is not automatically retried.
- Provider selection: auto uses local cache first and only fetches Yahoo on a cache miss; cache is offline-only; yahoo explicitly requests fresh data.

### Windows setup

    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -e .

### Commands

    python -m bharattrade status

    # Cache-first scan; Yahoo is used only if local cache is empty
    python -m bharattrade scan --symbols RELIANCE,TCS,INFY

    # Strictly offline scan
    python -m bharattrade scan --exchange BSE --symbols RELIANCE,TCS --provider cache

    # Force a fresh Yahoo request (may be rate-limited)
    python -m bharattrade scan --symbols TCS --provider yahoo

    # Import a CSV into local SQLite
    python -m bharattrade import-csv --file .\data\TCS.csv --symbol TCS --exchange NSE

    # Scan imported data without network access
    python -m bharattrade scan --symbols TCS --provider cache

CSV format (header names are case-insensitive):

    Date,Open,High,Low,Close,Volume
    2026-01-01,100,102,99,101,120000

At least 50 daily candles are required by the technical scanner. Import your own licensed/exported historical data; ensure the symbol and exchange match the intended listing. Imported and cached data remain on your computer.

## Scanner

- NSE (.NS) and BSE (.BO) symbol normalization
- Daily RSI (14), EMA (20/50), MACD and 20-day relative volume
- Transparent bullish / neutral / bearish scoring with reasons
- Per-symbol error handling
- Local SQLite cache and CSV-based offline research

Yahoo's chart endpoint is an unofficial data source for this project, not a guaranteed or licensed real-time feed. Do not use it for live execution. Signals are not buy/sell recommendations.

## Roadmap

- Configurable watchlists and scanner filters
- Trade planning with entry, stop-loss, target and INR position sizing
- Backtesting with brokerage, taxes, slippage and corporate-action handling
- Paper-trading ledger, journal and portfolio analytics
- Optional broker-data integration only if it can be done without always-on infrastructure

## Safety

Research and paper trading only. No live order placement is implemented. Validate data quality, timestamps, corporate actions, transaction costs, slippage and exchange rules before relying on results.

## Layout

    bharattrade/       Core application package
    config/            Safe default settings
    data/              Local data and SQLite cache (ignored by Git)
    tests/             Offline tests
    docs/              Design and adaptation notes

See THIRD_PARTY_NOTICES.md for attribution and licensing notes.
