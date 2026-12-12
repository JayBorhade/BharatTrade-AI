import unittest

import pandas as pd

from bharattrade.data_provider import normalize_symbol
from bharattrade.scanner import add_indicators


class ScannerTests(unittest.TestCase):
    def test_symbol_normalization(self):
        self.assertEqual(normalize_symbol("reliance"), "RELIANCE.NS")
        self.assertEqual(normalize_symbol("TCS", "BSE"), "TCS.BO")
        self.assertEqual(normalize_symbol("INFY.NS"), "INFY.NS")

    def test_indicators_are_added(self):
        close = pd.Series([100 + i for i in range(60)], dtype=float)
        frame = pd.DataFrame({"Close": close, "Volume": [1000] * 60})
        result = add_indicators(frame)
        for column in ("RSI14", "EMA20", "EMA50", "MACD", "MACD_SIGNAL", "VOLUME_RATIO"):
            self.assertIn(column, result.columns)
        self.assertGreater(float(result.iloc[-1]["EMA20"]), float(result.iloc[-1]["EMA50"]))
        self.assertGreater(float(result.iloc[-1]["RSI14"]), 50)

    def test_rejects_short_history(self):
        frame = pd.DataFrame({"Close": [100] * 20, "Volume": [1000] * 20})
        with self.assertRaises(ValueError):
            add_indicators(frame)


if __name__ == "__main__":
    unittest.main()
