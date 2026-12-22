"""One-off: which TradingView symbol carries the UPCOM index?"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import vn_stock_price_emailer as v

H = dict(v.HEADERS)
url = "https://scanner.tradingview.com/vietnam/scan"
for body in [
    {"filter": [{"left": "type", "operation": "equal", "right": "index"}],
     "columns": ["name", "description", "close", "change"], "range": [0, 100]},
    {"filter": [{"left": "name", "operation": "match", "right": "UPCOM"}],
     "columns": ["name", "description", "type", "close", "change"], "range": [0, 50]},
    {"symbols": {"tickers": ["HNX:UPCOMINDEX", "UPCOM:UPCOMINDEX", "HNX:UPINDEX", "UPCOM:UPINDEX",
                             "HNX:UPCOM", "HOSE:UPCOMINDEX", "HNX:HNXUPCOMINDEX", "HNX:301", "HNX:HNXINDEX"], "query": {"types": []}},
     "columns": ["name", "description", "close", "change"]},
]:
    try:
        r = requests.post(url, headers=H, json=body, timeout=30)
        print(f"\n{json.dumps(body)[:120]}\n  {r.status_code} {r.text[:3000]}")
    except Exception as e:
        print("ERROR", e)
for u in ["https://scanner.tradingview.com/global/scan", "https://scanner.tradingview.com/scan"]:
    try:
        r = requests.post(u, headers=H, json={"symbols": {"tickers": ["HNX:301"], "query": {"types": []}}, "columns": ["name", "description", "close", "change"]}, timeout=30)
        print(f"\n{u} HNX:301: {r.status_code} {r.text[:500]}")
    except Exception as e:
        print("ERROR", e)
for q in ["UPCOM"]:
    try:
        r = requests.get("https://symbol-search.tradingview.com/symbol_search/v3/",
                         params={"text": q, "country": "VN", "lang": "en", "search_type": "index"},
                         headers={**H, "Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"},
                         timeout=30)
        print(f"\nsymbol_search {q}: {r.status_code} {r.text[:1500]}")
    except Exception as e:
        print("ERROR", e)
