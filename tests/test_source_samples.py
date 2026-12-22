"""Run: python -m unittest discover tests

Each price source, read from a saved copy of its real answer
(tests/fixtures/sources/). See tests/source_samples.py.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import source_samples  # noqa: E402
from test_settings import load  # noqa: E402

emailer = load()

# A few tickers from each exchange keep the saved samples small.
TICKERS = ["VCB", "FPT", "VNM", "HPG", "SHS", "PVS", "ACV"]

# Name -> what to fetch. tools/capture_sources.py runs these live.
CHECKS = {
    "TradingView top stocks by market cap": lambda m: m.fetch_top_n_by_market_cap(50),
    "TradingView stock prices": lambda m: m.fetch_tradingview_stock_prices(TICKERS),
    "TradingView indices": lambda m: m.fetch_tradingview_indices(),
    "Yahoo Finance (fallback)": lambda m: (m.fetch_yahoo_stock_prices(TICKERS[:3]), m.fetch_yahoo_indices()),
    "MSN Finance (fallback)": lambda m: m.fetch_msn_stock_prices(TICKERS[:3]),
    "VNDirect indices": lambda m: m.fetch_vndirect_indices(),
}


class SavedSources(source_samples.SampleTestCase):
    module = emailer
    checks = CHECKS

    def assert_prices(self, prices, tickers, at_least):
        self.assertGreaterEqual(len(prices), at_least, f"only {sorted(prices)} priced")
        for ticker, row in prices.items():
            self.assertIn(ticker, tickers)
            # Prices are plain VND per share.
            self.assertTrue(1_000 <= row["close"] <= 2_000_000, (ticker, row))
            if row["prev_close"] is not None:
                self.assertTrue(0.5 < row["prev_close"] / row["close"] < 1.5, (ticker, row))
            self.assertGreaterEqual(row["volume"], 0)

    def assert_index(self, row, low, high):
        self.assertTrue(low <= row["close"] <= high, row)

    def fallback_or_skip(self, result, name):
        if not result:
            print(f"::warning::{name} gave nothing (blocked or changed)", file=sys.stderr)
            self.skipTest(f"{name} gave nothing")

    def test_top_by_market_cap(self):
        tickers = self.run_check("TradingView top stocks by market cap")
        self.assertGreaterEqual(len(tickers), 40)
        self.assertTrue(set(tickers.values()) <= {"HOSE", "HNX", "UPCOM"}, set(tickers.values()))
        self.assertIn("VCB", tickers)

    def test_tradingview_prices(self):
        prices = self.run_check("TradingView stock prices")
        self.assert_prices(prices, TICKERS, len(TICKERS) - 1)

    def test_tradingview_indices(self):
        indices = self.run_check("TradingView indices")
        self.assertIn("VN-Index", indices)
        self.assertIn("HNX-Index", indices)
        self.assert_index(indices["VN-Index"], 500, 5_000)
        self.assert_index(indices["HNX-Index"], 50, 2_000)
        if "UPCOM-Index" in indices:
            self.assert_index(indices["UPCOM-Index"], 30, 1_000)

    def test_yahoo(self):
        prices, indices = self.run_check("Yahoo Finance (fallback)")
        self.fallback_or_skip(prices or indices, "Yahoo Finance")
        if prices:
            self.assert_prices(prices, TICKERS[:3], 1)
        if indices:
            self.assert_index(indices["VN-Index"], 500, 5_000)

    def test_vndirect_indices(self):
        indices = self.run_check("VNDirect indices")
        self.fallback_or_skip(indices, "VNDirect")
        self.assertIn("UPCOM-Index", indices)
        self.assert_index(indices["UPCOM-Index"], 30, 1_000)

    def test_msn(self):
        prices = self.run_check("MSN Finance (fallback)")
        self.fallback_or_skip(prices, "MSN Finance")
        self.assert_prices(prices, TICKERS[:3], 1)


if __name__ == "__main__":
    unittest.main()
