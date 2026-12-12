import tempfile
import unittest
from pathlib import Path

import pandas as pd

from bharattrade.portfolio import (
    get_dividend_history, get_dividend_summary, get_portfolio, get_portfolio_analytics,
    get_portfolio_insights,
    get_trade_history, record_dividend, record_trade,
)
from bharattrade.storage import save_history


class PortfolioTests(unittest.TestCase):
    def test_buy_trade_and_cached_unrealised_pnl(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("TCS.NS", "BUY", 4, 2500, "2026-01-02", fees=20, db_path=db)
            dates = pd.date_range("2026-01-02", periods=2, freq="B")
            prices = pd.DataFrame({
                "Open": [2500, 2600], "High": [2550, 2650],
                "Low": [2480, 2580], "Close": [2520, 2640],
                "Volume": [1000, 1200],
            }, index=dates)
            save_history("TCS.NS", prices, db_path=db)
            holding = get_portfolio(db)[0]
            self.assertEqual(holding["quantity"], 4)
            self.assertEqual(holding["average_cost"], 2505)
            self.assertEqual(holding["market_value"], 10560)
            self.assertEqual(holding["unrealised_pnl"], 540)

    def test_sell_calculates_realised_pnl_and_reduces_holding(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("TCS", "BUY", 10, 100, "2026-01-02", fees=10, db_path=db)
            record_trade("TCS", "SELL", 4, 120, "2026-01-05", fees=2, db_path=db)
            holding = get_portfolio(db)[0]
            self.assertEqual(holding["quantity"], 6)
            self.assertAlmostEqual(holding["average_cost"], 101)
            self.assertAlmostEqual(holding["realised_pnl"], 74)

    def test_rejects_sell_beyond_available_quantity(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("INFY", "BUY", 2, 100, db_path=db)
            with self.assertRaisesRegex(ValueError, "only 2 shares"):
                record_trade("INFY", "SELL", 3, 110, db_path=db)

    def test_rejects_invalid_trade_values(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            invalid_trades = [
                ("TCS", "HOLD", 1, 100, 0),
                ("TCS", "BUY", 0, 100, 0),
                ("TCS", "BUY", 1, 0, 0),
                ("TCS", "BUY", 1, 100, -1),
                ("TCS", "BUY", 1, float("nan"), 0),
                ("TCS", "BUY", 1, float("inf"), 0),
                ("TCS", "BUY", 1, 100, float("nan")),
            ]
            for symbol, side, quantity, price, fees in invalid_trades:
                with self.subTest(side=side, quantity=quantity, price=price, fees=fees):
                    with self.assertRaises(ValueError):
                        record_trade(symbol, side, quantity, price, fees=fees, db_path=db)

    def test_plain_symbols_are_normalized_to_selected_exchange(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("TCS", "BUY", 2, 100, db_path=db, exchange="BSE")
            holding = get_portfolio(db)[0]
            self.assertEqual(holding["symbol"], "TCS.BO")

    def test_dividend_record_and_net_cash_calculation(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_dividend("ITC", 6.5, 4, "2026-07-10", tax_withheld=2.0, db_path=db)
            rows = get_dividend_history(db)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["symbol"], "ITC.NS")
            self.assertEqual(rows[0]["gross"], 26.0)
            self.assertEqual(rows[0]["tax_withheld"], 2.0)
            self.assertEqual(rows[0]["net"], 24.0)

    def test_dividend_summary_groups_by_year_and_symbol(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_dividend("ITC", 5, 10, "2026-06-01", db_path=db)
            record_dividend("ITC", 2, 10, "2026-11-01", tax_withheld=3, db_path=db)
            record_dividend("TCS", 10, 2, "2026-11-01", db_path=db)
            summary = get_dividend_summary(db)
            self.assertEqual(len(summary), 2)
            itc = next(item for item in summary if item["symbol"] == "ITC.NS")
            self.assertEqual(itc["gross"], 70.0)
            self.assertEqual(itc["tax_withheld"], 3.0)
            self.assertEqual(itc["net"], 67.0)

    def test_rejects_invalid_dividend_values(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            invalid = [
                ("ITC", 0, 10, 0),
                ("ITC", float("nan"), 10, 0),
                ("ITC", 5, 0, 0),
                ("ITC", 5, 10, -1),
                ("ITC", 5, 10, 51),
            ]
            for symbol, per_share, shares, tax in invalid:
                with self.subTest(per_share=per_share, shares=shares, tax=tax):
                    with self.assertRaises(ValueError):
                        record_dividend(symbol, per_share, shares, tax_withheld=tax, db_path=db)

    def test_trade_history_is_persisted(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("RELIANCE", "BUY", 1, 1400, "2026-02-01", db_path=db)
            history = get_trade_history(db)
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]["symbol"], "RELIANCE.NS")
            self.assertEqual(history[0]["side"], "BUY")


    def test_analytics_combines_open_pnl_realised_pnl_and_dividends(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("TCS", "BUY", 10, 100, "2026-01-02", fees=10, db_path=db)
            record_trade("TCS", "SELL", 4, 120, "2026-01-05", fees=2, db_path=db)
            dates = pd.date_range("2026-01-02", periods=2, freq="B")
            prices = pd.DataFrame({
                "Open": [100, 110], "High": [105, 115], "Low": [99, 108],
                "Close": [100, 110], "Volume": [1000, 1200],
            }, index=dates)
            save_history("TCS.NS", prices, db_path=db)
            record_dividend("TCS", 2, 6, "2026-02-01", tax_withheld=1, db_path=db)

            report = get_portfolio_analytics(db)
            summary = report["summary"]
            self.assertEqual(summary["open_positions"], 1)
            self.assertAlmostEqual(summary["open_cost"], 606.0)
            self.assertAlmostEqual(summary["market_value"], 660.0)
            self.assertAlmostEqual(summary["unrealised_pnl"], 54.0)
            self.assertAlmostEqual(summary["realised_pnl"], 74.0)
            self.assertAlmostEqual(summary["dividend_net"], 11.0)
            self.assertAlmostEqual(summary["combined_pnl"], 139.0)
            self.assertAlmostEqual(report["allocations"][0]["allocation_pct"], 100.0)
            self.assertEqual(report["trading"]["sell_records"], 1)
            self.assertEqual(report["trading"]["winning_sells"], 1)
            self.assertEqual(report["trading"]["win_rate_pct"], 100.0)

    def test_analytics_handles_missing_cached_prices_and_no_sells(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("ITC", "BUY", 2, 400, db_path=db)
            report = get_portfolio_analytics(db)
            self.assertEqual(report["summary"]["unpriced_positions"], 1)
            self.assertEqual(report["summary"]["market_value"], 0)
            self.assertEqual(report["allocations"], [])
            self.assertIsNone(report["trading"]["win_rate_pct"])
            self.assertIsNone(report["trading"]["average_realised_per_sell"])


    def test_insights_rank_open_returns_and_dividend_leader(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("TCS", "BUY", 2, 100, "2026-01-02", db_path=db)
            record_trade("ITC", "BUY", 2, 400, "2026-01-02", db_path=db)
            dates = pd.date_range("2026-01-02", periods=2, freq="B")
            for symbol, closes in (("TCS.NS", [100, 110]), ("ITC.NS", [400, 390])):
                prices = pd.DataFrame({
                    "Open": closes, "High": closes, "Low": closes,
                    "Close": closes, "Volume": [1000, 1100],
                }, index=dates)
                save_history(symbol, prices, db_path=db)
            record_dividend("ITC", 5, 2, "2026-02-01", db_path=db)
            record_dividend("TCS", 2, 2, "2026-02-01", db_path=db)

            report = get_portfolio_insights(db)
            self.assertEqual(report["summary"]["tracked_symbols"], 2)
            self.assertEqual(report["summary"]["open_positions"], 2)
            self.assertEqual(report["leaders"]["strongest_open_return"]["symbol"], "TCS.NS")
            self.assertEqual(report["leaders"]["weakest_open_return"]["symbol"], "ITC.NS")
            self.assertEqual(report["leaders"]["dividend_leader"]["symbol"], "ITC.NS")
            tcs = next(item for item in report["symbols"] if item["symbol"] == "TCS.NS")
            self.assertAlmostEqual(tcs["unrealised_return_pct"], 10.0)
            self.assertAlmostEqual(tcs["allocation_pct"], 22 / 100 * 100)

    def test_insights_empty_ledger_returns_neutral_observation(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            report = get_portfolio_insights(db)
            self.assertEqual(report["summary"]["tracked_symbols"], 0)
            self.assertIsNone(report["leaders"]["strongest_open_return"])
            self.assertIsNone(report["leaders"]["dividend_leader"])
            self.assertTrue(any("No portfolio transactions" in note for note in report["observations"]))



if __name__ == "__main__":
    unittest.main()
