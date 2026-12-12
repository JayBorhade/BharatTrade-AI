# Upstream adaptation plan

Source: https://github.com/Jakeschincariol/day-trader-skill

The upstream project contains eleven modular trading workflows and Python tools. It is built around US tickers, Nasdaq symbol directories, Yahoo Finance chart data, SEC EDGAR / House Clerk sources, USD risk configuration, and US exchange calendars/time rules.

## India port map

| Upstream capability | BharatTrade AI adaptation |
| --- | --- |
| Scanner | NSE/BSE cash-equity universe and Indian exchange symbols |
| News | Indian company announcements, exchange filings and reputable news sources |
| Entry / exit | IST timestamps and completed Indian-market candles |
| Time Machine | Backtesting and walk-forward validation on India-market data |
| Risk / budget | INR, Indian cash-equity constraints, brokerage/taxes/slippage |
| Broker ticket | Paper order ticket first; optional Kite Connect adapter only after testing |
| Alerts | Price/stop/target alerts with explicit market-session handling |
| Analyst | Indian-company filings and financial statements |
| Pelosi tracker | Excluded from initial India port; not relevant to domestic exchange disclosures |

## Porting principles

1. Reuse ideas, not US assumptions. Remove Nasdaq/NYSE/SEC/House Clerk dependencies from the Indian path.
2. Prefer licensed or broker-provided data for intraday decision-making. Yahoo/yfinance can be a research fallback, not an execution-grade feed.
3. Use timezone-aware timestamps (`Asia/Kolkata`).
4. Account for exchange holidays, special sessions, corporate actions, tick sizes, lot sizes where relevant, price bands/circuit filters and transaction costs.
5. Paper mode stays enabled. No live order code until a separate reviewed implementation and explicit user approval.
6. Signals are not guarantees of returns.
