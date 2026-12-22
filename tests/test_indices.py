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


class VNDirectIndices(unittest.TestCase):
    def test_reads_close_and_change(self):
        rows = {"VNINDEX": 1615.45, "HNX": 244.24, "UPCOM": 119.82}

        def fake_get(url, headers=None, params=None, timeout=None):
            code = params["q"].split(":", 1)[1]
            resp = mock.Mock()
            resp.raise_for_status.return_value = None
            resp.json.return_value = {"data": [{"code": code, "close": rows[code], "change": 0.16}]}
            return resp

        with mock.patch.object(emailer.requests, "get", side_effect=fake_get):
            result = emailer.fetch_vndirect_indices()
        self.assertEqual(result["UPCOM-Index"]["close"], 119.82)
        self.assertAlmostEqual(result["UPCOM-Index"]["prev_close"], 119.66)
        self.assertEqual(set(result), {"VN-Index", "HNX-Index", "UPCOM-Index"})

    def test_fills_only_what_is_missing(self):
        with mock.patch.object(emailer, "INDEX_SOURCES", [
            ("TradingView", lambda: {"VN-Index": {"close": 1.0, "prev_close": None},
                                     "HNX-Index": {"close": 2.0, "prev_close": None}}),
            ("VNDirect", lambda: {"VN-Index": {"close": 9.0, "prev_close": None},
                                  "UPCOM-Index": {"close": 3.0, "prev_close": None}}),
        ]):
            result = emailer.fetch_all_indices()
        self.assertEqual(result["VN-Index"]["close"], 1.0)
        self.assertEqual(result["UPCOM-Index"]["close"], 3.0)


if __name__ == "__main__":
    unittest.main()
