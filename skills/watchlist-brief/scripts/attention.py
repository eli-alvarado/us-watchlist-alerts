"""Optional attention table for the brief: daily mention counts and a sentiment index.

Off unless ASSETFEED_API_KEY is set (https://assetfeed.com/market-data/api?utm_source=github&utm_medium=pr&utm_campaign=integrations&utm_content=us-watchlist-alerts).
No prices, not a trading signal. The data is delayed, so every row carries its own date.

WATCHLIST_ATTENTION_DAYS  history to load (default 7; 3, 7, 14, 30, 90, 180 or 365)
WATCHLIST_ATTENTION_MAX   tickers per brief (default 15; two requests each)
"""
from __future__ import annotations
import os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
import quotes as qt

API_URL = "https://api.assetfeed.com/api/v2/get_chart_data"
DAYS = (3, 7, 14, 30, 90, 180, 365)
STOP = {
    401: "key rejected (HTTP 401), check ASSETFEED_API_KEY",
    402: "account quota used up (HTTP 402)",
    403: "key not allowed to read this (HTTP 403), try WATCHLIST_ATTENTION_DAYS=7",
    429: "rate limited (HTTP 429), try again later",
}


def _env_int(name, default):
    try:
        return int(os.environ.get(name) or default)
    except ValueError:
        return default


def api_key():
    return (os.environ.get("ASSETFEED_API_KEY") or "").strip()


def _series(key, symbol, asset_class, kind, days):
    query = urllib.parse.urlencode({"class": asset_class, "identifier": symbol, "kind": kind, "days": days})
    payload = qt._get(f"{API_URL}?{query}", headers={"Authorization": f"Bearer {key}"},
                      retries=0, provider="assetfeed")
    if not isinstance(payload, dict) or not payload.get("success"):
        raise ValueError("unsuccessful response")
    series = (payload.get("data") or {}).get("series") or []
    return sorted((str(p["date"]), float(p["value"])) for p in series if p.get("value") is not None)


def _row(symbol, mentions, index):
    row = {"symbol": symbol, "date": None, "mentions": None, "mentions_vs_earlier_pct": None,
           "sentiment_index": None, "sentiment_change": None}
    if mentions:
        row["date"], row["mentions"] = mentions[-1]
        earlier = [v for _, v in mentions[:-1]]
        if earlier and sum(earlier):
            row["mentions_vs_earlier_pct"] = (row["mentions"] / (sum(earlier) / len(earlier)) - 1) * 100
    if index:
        row["date"] = max(row["date"] or "", index[-1][0])
        row["sentiment_index"] = index[-1][1]
        if len(index) > 1:
            row["sentiment_change"] = index[-1][1] - index[0][1]
    return row


def _ticker(key, symbol, days):
    """Try the stock class first; HTTP 422 means not covered there, so try ETF."""
    for asset_class in ("stock", "etf"):
        try:
            mentions = _series(key, symbol, asset_class, "mentions", days)
            index = _series(key, symbol, asset_class, "index", days)
        except qt.QuoteError as e:
            if e.status == 422:
                continue
            raise
        return _row(symbol, mentions, index)
    return _row(symbol, [], [])


def collect(symbols):
    """Return ``{"days", "tickers", "note"}``, or None when the feature is off."""
    key = api_key()
    if not key or not symbols:
        return None
    days = _env_int("WATCHLIST_ATTENTION_DAYS", 7)
    days = days if days in DAYS else 7
    limit = max(1, _env_int("WATCHLIST_ATTENTION_MAX", 15))
    rows, failed, notes = [], [], []
    for symbol in symbols[:limit]:
        try:
            rows.append(_ticker(key, symbol, days))
        except qt.QuoteError as e:
            if e.status in STOP:
                notes.append(STOP[e.status])
                break
            failed.append(symbol)
        except (ValueError, KeyError, TypeError):
            failed.append(symbol)
    if failed:
        notes.append("no answer for " + ", ".join(failed))
    if len(symbols) > limit:
        notes.append(f"first {limit} of {len(symbols)} tickers")
    return {"source": "assetfeed", "days": days, "tickers": rows, "note": "; ".join(notes)}


def _cell(value, pattern):
    return "-" if value is None else pattern.format(value)


def lines(data):
    """Markdown lines for brief.py."""
    if not data:
        return []
    out = ["", f"**Attention, last {data['days']} days** (AssetFeed, delayed, not a signal)", ""]
    if data["tickers"]:
        out += ["| Ticker | As of | Mentions | vs earlier days | Sentiment index | Change |",
                "|---|---|---|---|---|---|"]
        for r in data["tickers"]:
            out.append(f"| {r['symbol']} | {r['date'] or 'no data'} | {_cell(r['mentions'], '{:.0f}')} | "
                       f"{_cell(r['mentions_vs_earlier_pct'], '{:+.0f}%')} | "
                       f"{_cell(r['sentiment_index'], '{:.2f}')} | {_cell(r['sentiment_change'], '{:+.2f}')} |")
    if data["note"]:
        out += ["", f"_Attention note: {data['note']}._"]
    return out
