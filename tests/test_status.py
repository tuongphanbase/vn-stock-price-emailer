"""Run: python -m unittest discover tests

A run with no prices sends nothing and leaves an error note for the dashboard.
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


class StatusNotes(unittest.TestCase):
    def generate(self, prices):
        cwd = os.getcwd()
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                with mock.patch.object(emailer, "resolve_watchlist"), \
                        mock.patch.object(emailer, "WATCHLIST", ["AAA", "BBB", "CCC"]), \
                        mock.patch.object(emailer, "fetch_all_stock_prices", return_value=(prices, {})), \
                        mock.patch.object(emailer, "should_send", return_value=False), \
                        mock.patch.object(emailer, "fetch_all_indices", return_value={}), \
                        mock.patch.object(emailer, "append_history"), \
                        mock.patch.object(emailer, "save_index_history"), \
                        contextlib.redirect_stdout(out):
                    emailer.cmd_generate()
                with open(emailer.EMAIL_BODY_FILE) as f:
                    body = f.read()
            finally:
                os.chdir(cwd)
        return out.getvalue(), body

    def test_no_prices_is_an_error(self):
        out, body = self.generate({})
        self.assertIn("::error title=bot-status::", out)
        self.assertEqual(body, "")

    def test_many_missing_tickers_is_a_warning(self):
        out, _ = self.generate({"AAA": {"close": 1.0}})
        self.assertIn("::warning title=bot-status::Thiếu giá 2/3 mã: BBB, CCC.", out)


if __name__ == "__main__":
    unittest.main()
