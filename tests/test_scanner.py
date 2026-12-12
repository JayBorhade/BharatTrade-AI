import tempfile
import unittest
from pathlib import Path
import pandas as pd
from bharattrade.data_provider import import_csv_history, normalize_symbol
from bharattrade.scanner import add_indicators
from bharattrade.storage import load_history, save_history

class ScannerTests(unittest.TestCase):
    def test_symbol_normalization(self):
        self.assertEqual(normalize_symbol("reliance"), "RELIANCE.NS")
        self.assertEqual(normalize_symbol("TCS", "BSE"), "TCS.BO")
        self.assertEqual(normalize_symbol("INFY.NS"), "INFY.NS")

    def test_indicators_are_added(self):
        close = pd.Series([100+i for i in range(60)], dtype=float)
        result = add_indicators(pd.DataFrame({"Close":close,"Volume":[1000]*60}))
        for col in ("RSI14","EMA20","EMA50","MACD","MACD_SIGNAL","VOLUME_RATIO"):
            self.assertIn(col, result.columns)
        self.assertGreater(float(result.iloc[-1]["EMA20"]), float(result.iloc[-1]["EMA50"]))
        self.assertGreater(float(result.iloc[-1]["RSI14"]), 50)

    def test_rejects_short_history_with_actual_count(self):
        frame = pd.DataFrame({"Close":[100]*20,"Volume":[1000]*20})
        with self.assertRaisesRegex(ValueError, "received 20"):
            add_indicators(frame)

    def test_sqlite_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "prices.sqlite3"
            dates = pd.date_range("2025-01-01", periods=55, freq="B")
            frame = pd.DataFrame({"Open":range(100,155),"High":range(101,156),
                "Low":range(99,154),"Close":range(100,155),"Volume":[1000]*55}, index=dates)
            save_history("TCS.NS", frame, db_path=db)
            loaded = load_history("TCS.NS", db_path=db)
            self.assertEqual(len(loaded), 55)
            self.assertEqual(float(loaded.iloc[-1]["Close"]), 154.0)

    def test_csv_import_into_local_store(self):
        with tempfile.TemporaryDirectory() as folder:
            csv_path, db = Path(folder)/"tcs.csv", Path(folder)/"prices.sqlite3"
            dates = pd.date_range("2025-01-01", periods=3, freq="B")
            pd.DataFrame({"Date":dates,"Open":[100,101,102],"High":[101,102,103],
                "Low":[99,100,101],"Close":[100,101,102],"Volume":[1000,1100,1200]}).to_csv(csv_path,index=False)
            count = import_csv_history(csv_path, "TCS", "NSE", db_path=db)
            self.assertEqual(count, 3)
            self.assertEqual(len(load_history("TCS.NS", db_path=db)), 3)

if __name__ == "__main__":
    unittest.main()
