import tempfile
import unittest
from pathlib import Path

import pandas as pd

from bharattrade.portfolio import get_portfolio, get_trade_history, record_trade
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

    def test_trade_history_is_persisted(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "portfolio.sqlite3"
            record_trade("RELIANCE", "BUY", 1, 1400, "2026-02-01", db_path=db)
            history = get_trade_history(db)
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]["symbol"], "RELIANCE.NS")
            self.assertEqual(history[0]["side"], "BUY")


if __name__ == "__main__":
    unittest.main()
