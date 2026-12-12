import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from bharattrade.data_provider import (
    DataProviderError,
    _fetch_yahoo_chart,
    import_csv_history,
    normalize_symbol,
)
from bharattrade.scanner import add_indicators
from bharattrade.storage import load_history, save_history


class ScannerTests(unittest.TestCase):
    def test_symbol_normalization(self):
        self.assertEqual(normalize_symbol("reliance"), "RELIANCE.NS")
        self.assertEqual(normalize_symbol("TCS", "BSE"), "TCS.BO")
        self.assertEqual(normalize_symbol("INFY.NS"), "INFY.NS")

    def test_rejects_empty_or_unsupported_symbol(self):
        with self.assertRaises(ValueError):
            normalize_symbol(" ")
        with self.assertRaises(ValueError):
            normalize_symbol("TCS", "OTHER")

    def test_indicators_are_added(self):
        close = pd.Series([100 + i for i in range(60)], dtype=float)
        result = add_indicators(pd.DataFrame({"Close": close, "Volume": [1000] * 60}))
        for col in ("RSI14", "EMA20", "EMA50", "MACD", "MACD_SIGNAL", "VOLUME_RATIO"):
            self.assertIn(col, result.columns)
        self.assertGreater(float(result.iloc[-1]["EMA20"]), float(result.iloc[-1]["EMA50"]))
        self.assertGreater(float(result.iloc[-1]["RSI14"]), 50)

    def test_rejects_short_history_with_actual_count(self):
        frame = pd.DataFrame({"Close": [100] * 20, "Volume": [1000] * 20})
        with self.assertRaisesRegex(ValueError, "received 20"):
            add_indicators(frame)

    def test_indicators_reject_missing_columns(self):
        with self.assertRaisesRegex(ValueError, "Close and Volume"):
            add_indicators(pd.DataFrame({"Close": [100] * 60}))

    def test_sqlite_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "prices.sqlite3"
            dates = pd.date_range("2025-01-01", periods=55, freq="B")
            frame = pd.DataFrame({
                "Open": range(100, 155), "High": range(101, 156),
                "Low": range(99, 154), "Close": range(100, 155),
                "Volume": [1000] * 55,
            }, index=dates)
            save_history("TCS.NS", frame, db_path=db)
            loaded = load_history("TCS.NS", db_path=db)
            self.assertEqual(len(loaded), 55)
            self.assertEqual(float(loaded.iloc[-1]["Close"]), 154.0)

    def test_csv_import_into_local_store(self):
        with tempfile.TemporaryDirectory() as folder:
            csv_path, db = Path(folder) / "tcs.csv", Path(folder) / "prices.sqlite3"
            dates = pd.date_range("2025-01-01", periods=3, freq="B")
            pd.DataFrame({
                "Date": dates, "Open": [100, 101, 102], "High": [101, 102, 103],
                "Low": [99, 100, 101], "Close": [100, 101, 102],
                "Volume": [1000, 1100, 1200],
            }).to_csv(csv_path, index=False)
            count = import_csv_history(csv_path, "TCS", "NSE", db_path=db)
            self.assertEqual(count, 3)
            self.assertEqual(len(load_history("TCS.NS", db_path=db)), 3)

    def test_csv_import_supports_marketscreen_headers_and_eq_series(self):
        with tempfile.TemporaryDirectory() as folder:
            csv_path, db = Path(folder) / "tcs.csv", Path(folder) / "prices.sqlite3"
            pd.DataFrame({
                "Date": ["2026-01-02", "2026-01-02", "2026-01-05"],
                "Series": ["EQ", "BL", "EQ"],
                "ISIN": ["INE467B01029"] * 3,
                "Open (INR)": [100, 999, 101],
                "High (INR)": [102, 999, 103],
                "Low (INR)": [99, 999, 100],
                "Close (INR)": [101, 999, 102],
                "Volume": [1000, 999999, 1200],
            }).to_csv(csv_path, index=False)
            count = import_csv_history(csv_path, "TCS", "NSE", db_path=db)
            loaded = load_history("TCS.NS", db_path=db)
            self.assertEqual(count, 2)
            self.assertEqual(len(loaded), 2)
            self.assertEqual(float(loaded.iloc[0]["Close"]), 101.0)

    def test_csv_import_rejects_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            import_csv_history("does-not-exist.csv", "TCS")

    @patch("bharattrade.data_provider.requests.get")
    def test_yahoo_rate_limit_is_reported_without_retry(self, mocked_get):
        mocked_get.return_value = Mock(status_code=429)
        with self.assertRaisesRegex(DataProviderError, "HTTP 429"):
            _fetch_yahoo_chart("TCS.NS", "2y", "1d")
        mocked_get.assert_called_once()


if __name__ == "__main__":
    unittest.main()
