# BharatTrade AI

A local-first Indian-market trading research and paper-trading toolkit inspired by the upstream day-trader-skill project.

## Current status — Portfolio Insights v0.7.0

The project runs locally on your computer. It does not require a VPS, public server, static IP, broker account or paid API for its current features. No live order placement is implemented.

### Data options

- Local SQLite cache: historical OHLCV candles are stored in data/market_data.sqlite3 (ignored by Git).
- CSV import: import historical OHLCV files and scan them offline. The importer accepts standard Date/Open/High/Low/Close/Volume headers and INR-labelled headers such as Open (INR); when a Series column includes EQ rows, non-EQ rows are excluded.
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

    # Import a CSV into local SQLite
    python -m bharattrade import-csv --file .\data\TCS.csv --symbol TCS --exchange NSE

    # Scan imported data without network access
    python -m bharattrade scan --symbols TCS --provider cache

    # Record a paper/research BUY or SELL transaction (no broker order is sent)
    # Plain symbols default to NSE; choose BSE explicitly when needed
    python -m bharattrade portfolio add --symbol TCS --side BUY --quantity 4 --price 2500 --fees 20
    python -m bharattrade portfolio add --symbol TCS --exchange BSE --side BUY --quantity 4 --price 2500

    # Show holdings, average cost, cached-price market value and P&L
    python -m bharattrade portfolio show

    # Review the transaction ledger
    python -m bharattrade portfolio history

    # Record cash dividend received (gross amount is per-share x shares)
    python -m bharattrade portfolio dividend add --symbol ITC --per-share 6.50 --shares 4 --date 2026-07-10 --tax 0

    # Review dividend payments and net cash totals
    python -m bharattrade portfolio dividends

    # Per-symbol return, dividend and allocation observations
    python -m bharattrade portfolio insights

CSV format (header names are case-insensitive; INR suffixes are accepted):

    Date,Open,High,Low,Close,Volume
    2026-01-01,100,102,99,101,120000

At least 50 daily candles are required by the technical scanner. Import historical data you are entitled to use; ensure the symbol and exchange match the intended listing. Imported and cached data remain on your computer. A third-party example source is the MarketScreen TCS raw OHLCV page at https://marketscreen.in/data/ohlcv/TCS/; check its coverage and data terms before use.

## Scanner

- NSE (.NS) and BSE (.BO) symbol normalization
- Daily RSI (14), EMA (20/50), MACD and 20-day relative volume
- Transparent bullish / neutral / bearish scoring with reasons
- Per-symbol error handling
- Local SQLite cache and CSV-based offline research

## Portfolio ledger

- Local SQLite transaction ledger for BUY and SELL records
- Weighted-average cost basis, realised P&L and open quantity
- Unrealised P&L and market value when a cached closing price is available
- Normalizes plain symbols to the selected exchange (.NS for NSE, .BO for BSE)
- Rejects invalid/non-finite prices and fees, and sells larger than the recorded open quantity
- Fees can be entered manually; taxes and statutory charges are not estimated automatically
- Does not connect to a broker or place orders

Portfolio P&L is an estimate based on entered transactions and the latest locally cached candle, not a live quote or tax statement.

Yahoo's chart endpoint is an unofficial data source for this project, not a guaranteed or licensed real-time feed. Do not use it for live execution. Signals are not buy/sell recommendations.

## Portfolio analytics

Run `python -m bharattrade portfolio analytics` to view open cost basis, cached market value, realised and unrealised P&L, net recorded dividends, holding allocation weights, and sell-record trading statistics. Unrealised P&L and allocation only include holdings with locally cached closing prices. Win rate treats each SELL record as one exit observation. Figures are ledger estimates, not live broker or tax statements.

## Portfolio insights

Run `python -m bharattrade portfolio insights` for a per-symbol breakdown of cached open-position return, realised P&L, recorded net dividends and allocation weight. It highlights the strongest and weakest priced open-position returns, largest allocation and largest recorded dividend total, plus simple concentration and missing-price observations. Returns are measured against the remaining open cost basis and are not annualised. Dividend totals are cash-ledger entries, not dividend yield; eligibility dates and historical capital are not modelled. This report is descriptive and does not generate buy/sell recommendations.

## Dividend ledger

- Record cash dividends received per share and eligible share count
- Store payment date, optional tax withheld, gross and net cash received
- Review payment history and yearly totals grouped by symbol
- Dividend records are separate from BUY/SELL trades and do not change share holdings
- Enter actual cash received details; this is not an automatic corporate-actions feed or tax calculation

## Roadmap

- Configurable watchlists and scanner filters
- Trade planning with entry, stop-loss, target and INR position sizing
- Backtesting with brokerage, taxes, slippage and corporate-action handling
- Portfolio allocation, performance insights and trading statistics
- Optional broker-data integration only if it can be done without always-on infrastructure

## Safety

Research and paper trading only. No live order placement is implemented. Validate data quality, timestamps, corporate actions, transaction costs, slippage and exchange rules before relying on results.

## Layout

    bharattrade/       Core application package
    config/            Safe default settings
    data/              Local data and SQLite cache (ignored by Git)
    tests/             Offline tests
    docs/              Design and adaptation notes

Run local checks with python -m unittest discover -s tests -v. GitHub Actions also runs the suite on Python 3.10–3.13 for pushes and pull requests. See docs/TESTING_CHECKLIST.md for the manual CSV-import and offline-scan exercise. See THIRD_PARTY_NOTICES.md for attribution and licensing notes.
