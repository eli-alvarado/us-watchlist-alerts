"""Attention table in the brief. No network: quotes._get is mocked."""
import datetime as dt, io, json, os, sys, unittest, urllib.parse
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import attention, brief, quotes as qt

# Seven daily points ending the day before yesterday.
LAST = dt.date.today() - dt.timedelta(days=2)
DATES = [(LAST - dt.timedelta(days=6 - i)).isoformat() for i in range(7)]
VALUES = {"mentions": [10, 10, 10, 10, 10, 10, 25], "index": [50, 51, 49, 52, 53, 54, 58.5]}


class FakeApi:
    def __init__(self, status=None):
        self.status, self.calls, self.headers = status or {}, [], []

    def __call__(self, url, headers=None, timeout=None, retries=2, provider="http", raw=False):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        self.calls.append(q)
        self.headers.append(headers)
        code = self.status.get((q["identifier"], q["class"]))
        if code:
            raise qt.QuoteError(provider, "request failed", status=code)
        series = [{"date": d, "value": v} for d, v in zip(DATES, VALUES[q["kind"]])]
        return {"success": True, "data": {"series": series}}


class AttentionTests(unittest.TestCase):
    def setUp(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("WATCHLIST_", "ASSETFEED_"))}
        env["ASSETFEED_API_KEY"] = "test-key"
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def collect(self, symbols, status=None):
        api = FakeApi(status)
        with mock.patch.object(qt, "_get", api):
            return attention.collect(symbols), api

    def test_off_without_key(self):
        os.environ["ASSETFEED_API_KEY"] = ""
        data, api = self.collect(["NVDA"])
        self.assertIsNone(data)
        self.assertEqual(api.calls, [])
        self.assertEqual(attention.lines(data), [])

    def test_seven_delayed_days(self):
        data, api = self.collect(["NVDA"])
        self.assertIn(f"| NVDA | {DATES[-1]} | 25 | +150% | 58.50 | +8.50 |", attention.lines(data))
        self.assertEqual({c["days"] for c in api.calls}, {"7"})
        self.assertEqual(api.headers[0], {"Authorization": "Bearer test-key"})

    def test_etf_fallback_and_uncovered_symbol(self):
        data, _ = self.collect(["SPY", "ZZZ"], {("SPY", "stock"): 422, ("ZZZ", "stock"): 422, ("ZZZ", "etf"): 422})
        self.assertEqual(data["tickers"][0]["mentions"], 25)
        self.assertIsNone(data["tickers"][1]["date"])
        self.assertIn("| ZZZ | no data | - | - | - | - |", attention.lines(data))

    def test_account_errors_stop_at_once(self):
        for code in (401, 402, 403, 429):
            data, api = self.collect(["AAPL", "MSFT"], {("AAPL", "stock"): code})
            self.assertIn(f"HTTP {code}", data["note"])
            self.assertEqual(len(api.calls), 1)

    def test_one_failure_keeps_the_others_and_respects_the_limit(self):
        os.environ["WATCHLIST_ATTENTION_MAX"] = "2"
        data, _ = self.collect(["AAPL", "MSFT", "NVDA"], {("AAPL", "stock"): 500})
        self.assertEqual([r["symbol"] for r in data["tickers"]], ["MSFT"])
        self.assertIn("no answer for AAPL", data["note"])
        self.assertIn("first 2 of 3", data["note"])
        self.assertNotIn("test-key", "\n".join(attention.lines(data)))

    def test_brief_fixture_mode_stays_offline(self):
        root = os.path.join(os.path.dirname(__file__), "..", "examples")
        argv = ["--watchlist", os.path.join(root, "watchlist.json"),
                "--fixture", os.path.join(root, "quotes-fixture.json"), "--format", "json"]
        out = io.StringIO()
        with mock.patch.object(attention, "collect", side_effect=AssertionError("network")), \
             mock.patch.object(brief.mc, "refresh_official_calendar"), redirect_stdout(out):
            self.assertEqual(brief.main(argv), 0)
        self.assertNotIn("attention", json.loads(out.getvalue()))


if __name__ == "__main__":
    unittest.main()
