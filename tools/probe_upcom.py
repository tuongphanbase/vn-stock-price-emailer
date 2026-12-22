"""One-off: find a source for the UPCOM index close."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import vn_stock_price_emailer as v
H = dict(v.HEADERS)
tries = [
    ("GET", "https://api-finfo.vndirect.com.vn/v4/vnmarket_prices", {"sort": "date", "size": 3, "q": "code:UPCOM"}),
    ("GET", "https://finfo-api.vndirect.com.vn/v4/vnmarket_prices", {"sort": "date", "size": 3, "q": "code:UPCOM"}),
    ("GET", "https://api-finfo.vndirect.com.vn/v4/vnmarket_prices", {"sort": "date", "size": 2, "q": "code:HNX"}),
    ("GET", "https://query1.finance.yahoo.com/v1/finance/search", {"q": "UPCOM", "quotesCount": 10}),
    ("GET", "https://iboard-query.ssi.com.vn/exchange-index/UPCOMINDEX", {"hasHistory": "false"}),
    ("GET", "https://apipubaws.tcbs.com.vn/stock-insight/v1/stock/bars-long-term", {"ticker": "UPCOM", "type": "index", "resolution": "D", "countBack": 3}),
]
for method, url, params in tries:
    try:
        r = requests.request(method, url, params=params, headers=H, timeout=30)
        print(f"\n{url} {params}\n  {r.status_code} {r.url}\n  {r.text[:800]}")
    except Exception as e:
        print(f"\n{url}: ERROR {e}")
