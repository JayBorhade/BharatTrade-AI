# BharatTrade AI — Local Testing Checklist

This checklist validates the current local-first data and scanner milestone. It does not place orders or require broker credentials.

## 1. Update your local checkout

Open PowerShell in the repository folder:

```powershell
cd C:\Users\Jay\BharatTrade-AI
git pull origin main
```

If Git reports a local merge conflict, stop and share the full message before choosing a resolution.

## 2. Install and run the automated tests

Make sure the project's virtual environment is active (the terminal prompt should show `.venv`).

```powershell
python -m pip install -e .
python -m unittest discover -s tests -v
```

Expected: all tests pass. The suite covers symbol normalization, indicator calculations, invalid input, SQLite storage, CSV import, MarketScreen-style headers, EQ-series filtering and Yahoo HTTP 429 handling.

## 3. Download a real TCS sample

Open the TCS historical OHLCV page in your browser:

https://marketscreen.in/data/ohlcv/TCS/

Choose **Raw CSV** (not Adjusted CSV). Save it as:

`C:\Users\Jay\BharatTrade-AI\data\TCS.csv`

The source page identifies the dataset as NSE CM UDiFF bhavcopy data and lists its coverage and row count. Treat it as a third-party historical dataset; verify its date range and values before relying on it. Do not use it for live trading.

## 4. Import and scan offline

```powershell
python -m bharattrade import-csv --file .\data\TCS.csv --symbol TCS --exchange NSE
python -m bharattrade scan --symbols TCS --provider cache
```

Expected:
- Import reports the number of imported candles.
- Scan returns a technical observation for TCS, not an ERROR.
- No Yahoo request is made because `--provider cache` is offline-only.

## 5. Check offline behavior

Temporarily rename the CSV after import (for example, `TCS.csv` to `TCS-source-backup.csv`) and run the cache scan again:

```powershell
python -m bharattrade scan --symbols TCS --provider cache
```

It should still work because the candles are stored in `data\market_data.sqlite3`. Rename the CSV back afterward if you want to keep it.

## 6. Send me the results

Share:
1. The final summary from the unit-test command (e.g. `Ran N tests ... OK`).
2. The output of the CSV import command.
3. The complete TCS scan output.

If anything fails, copy the complete traceback. Do not share API keys, passwords, broker tokens or other secrets.

## Safety boundary

This milestone is research and paper-trading infrastructure only. A BULLISH/BEARISH label is not a buy/sell recommendation. No live order placement is enabled.
