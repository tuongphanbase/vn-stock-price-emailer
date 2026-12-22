"""The history chart: which stocks it shows and how it reaches the email."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from datetime import timedelta
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_settings import load  # noqa: E402

emailer = load()


class ChartTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        for name in ("HISTORY_FILE", "INDEX_HISTORY_FILE", "CHART_FILE", "EMAIL_BODY_FILE", "EMAIL_HTML_FILE",
                     "STATE_FILE"):
            if hasattr(emailer, name):
                patch = mock.patch.object(emailer, name, os.path.basename(getattr(emailer, name)))
                patch.start()
                self.addCleanup(patch.stop)

    def history(self, rows):
        with open(emailer.HISTORY_FILE, "w") as f:
            f.write("timestamp,ticker,close\n")
            for days_ago, ticker, close in rows:
                f.write(f"{emailer.now_vn() - timedelta(days=days_ago):%Y-%m-%d %H:%M},{ticker},{close}\n")

    def test_movers(self):
        self.history([(10, "UP", 100), (5, "UP", 110), (10, "DOWN", 100), (10, "FLAT", 100),
                      (10, "SPLIT", 100), (10, "GONE", 100), (9, "GONE", 90)])
        prices = {"UP": {"close": 120.0}, "DOWN": {"close": 95.0}, "FLAT": {"close": 100.0},
                  "SPLIT": {"close": 50.0}, "NEW": {"close": 7.0}}
        chart = emailer.history_chart(prices, {})
        self.assertEqual([line.split(":")[0] for line in chart["text"]], ["- UP", "- DOWN"])
        self.assertIn("▲ +20,0%", chart["text"][0])

    def test_no_history(self):
        self.assertIn("Chưa đủ lịch sử", emailer.history_chart({"UP": {"close": 1.0}}, {})["html"])

    def test_indices_are_recorded_once_a_day_and_charted(self):
        with open(emailer.INDEX_HISTORY_FILE, "w") as f:
            f.write("date,index,close\n2020-01-01,VN-Index,900\n"
                    f"{(emailer.now_vn() - timedelta(days=2)).date()},VN-Index,1700\n")
        emailer.save_index_history({"VN-Index": {"close": 1710.0}})
        emailer.save_index_history({"VN-Index": {"close": 1717.0}})
        self.assertEqual([v for _, v in emailer.load_index_history()["VN-Index"]], [1700.0, 1717.0])
        chart = emailer.history_chart({}, {"VN-Index": {"close": 1717.0}})
        self.assertIn("VN-Index: 1.717,00, ▲ +1,0%", chart["text"][0])

    def test_email_carries_the_image(self):
        self.history([(10, "AAA", 100), (5, "AAA", 110)])
        with mock.patch.object(emailer, "resolve_watchlist"), \
                mock.patch.object(emailer, "WATCHLIST", ["AAA"]), \
                mock.patch.object(emailer, "fetch_all_stock_prices", return_value=({"AAA": {"close": 111.0}}, {})), \
                mock.patch.object(emailer, "fetch_all_indices", return_value={"VN-Index": {"close": 1700.0}}), \
                mock.patch.multiple(emailer, GMAIL_ADDRESS="a@example.com", GMAIL_APP_PASSWORD="x",
                                    STOCK_RECIPIENT="b@example.com"), \
                mock.patch.object(emailer.botkit, "send_email") as send, \
                contextlib.redirect_stdout(io.StringIO()):
            emailer.cmd_generate()
            emailer.cmd_send()
        msg = send.call_args[0][0]
        self.assertEqual([p["Content-ID"] for p in msg.walk() if p.get_content_type() == "image/png"],
                         ["<stockchart>"])
        html = next(p for p in msg.walk() if p.get_content_type() == "text/html").get_payload(decode=True).decode()
        self.assertIn("cid:stockchart", html)
        self.assertTrue(os.path.exists(emailer.INDEX_HISTORY_FILE))


if __name__ == "__main__":
    unittest.main()
