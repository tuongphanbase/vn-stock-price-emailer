"""Run: python -m unittest discover tests

The UPCOM index is read whichever exchange prefix TradingView answers with.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_settings import load  # noqa: E402

emailer = load()


class TradingViewIndices(unittest.TestCase):
    def test_upcom_under_hnx_prefix(self):
        def fake_scan(tickers, columns, url=None):
            self.assertIn("HNX:UPCOMINDEX", tickers)
            return {"VNINDEX": {"close": 1600.0, "change": 1.0},
                    "UPCOMINDEX": {"close": 110.0, "change": -1.0}}

        with mock.patch.object(emailer, "_tradingview_scan", side_effect=fake_scan):
            result = emailer.fetch_tradingview_indices()
        self.assertEqual(result["UPCOM-Index"]["close"], 110.0)
        self.assertAlmostEqual(result["UPCOM-Index"]["prev_close"], 110.0 / 0.99)
        self.assertNotIn("HNX-Index", result)


if __name__ == "__main__":
    unittest.main()
