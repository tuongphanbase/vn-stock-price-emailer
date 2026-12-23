"""Run: python -m unittest discover tests

With INDEX_ALERT_PERCENT the bot emails only when VN-Index, HNX-Index or
UPCOM-Index moved that much on the day, once per index and day; the price
files the morning summary reads are still saved on every run.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_settings import load  # noqa: E402

emailer = load()

PRICES = {"AAA": {"close": 10.0}}


def idx(close, prev):
    return {"close": close, "prev_close": prev}


class IndexAlerts(unittest.TestCase):
    def generate(self, indices):
        out = io.StringIO()
        with mock.patch.object(emailer, "resolve_watchlist"), \
                mock.patch.object(emailer, "WATCHLIST", ["AAA"]), \
                mock.patch.object(emailer, "INDEX_ALERT_PERCENT", 2.0), \
                mock.patch.object(emailer, "fetch_all_stock_prices", return_value=(PRICES, {})), \
                mock.patch.object(emailer, "fetch_all_indices", return_value=indices), \
                mock.patch.object(emailer, "history_chart", return_value={"png": None}), \
                mock.patch.object(emailer, "format_email_body", return_value="body"), \
                mock.patch.object(emailer, "format_email_html", return_value="<p>body</p>"), \
                mock.patch.object(emailer, "append_history") as hist, \
                mock.patch.object(emailer, "save_index_history"), \
                mock.patch.object(emailer, "save_prices"), \
                contextlib.redirect_stdout(out):
            emailer.cmd_generate()
        with open(emailer.EMAIL_BODY_FILE) as f:
            return f.read(), hist

    def setUp(self):
        self.cwd = os.getcwd()
        self.tmp = tempfile.TemporaryDirectory()
        os.chdir(self.tmp.name)

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def test_small_day_moves_send_nothing_but_keep_history(self):
        body, hist = self.generate({"VN-Index": idx(1610, 1600), "HNX-Index": idx(229, 230)})
        self.assertEqual(body, "")
        hist.assert_called_once_with(PRICES)

    def test_big_move_sends_once_a_day(self):
        indices = {"VN-Index": idx(1560, 1600), "HNX-Index": idx(229, 230)}  # VN-Index -2.5%
        body, _ = self.generate(indices)
        self.assertEqual(body, "body")
        body, _ = self.generate(indices)  # next run the same day
        self.assertEqual(body, "")
        indices["UPCOM-Index"] = idx(113, 110)  # another index crosses: new email
        body, _ = self.generate(indices)
        self.assertEqual(body, "body")

    def test_index_day_moves(self):
        moves = emailer.index_day_moves({"A": idx(98, 100), "B": idx(103, 100), "C": idx(101, None)}, 2)
        self.assertEqual([m[0] for m in moves], ["B", "A"])


if __name__ == "__main__":
    unittest.main()
