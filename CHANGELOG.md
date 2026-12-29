# Changelog

## Unreleased

- **Optional attention table in the brief.** With `ASSETFEED_API_KEY` set, `brief.py` (and the `morning_brief` MCP tool) adds mention counts and a sentiment index per ticker for the last 7 days. Without the key, and in fixture mode, nothing changes and nothing is requested.
- **CLI + stdio MCP end-to-end smoke test.** `tests/test_e2e_smoke.py` runs the real CLI scripts and `mcp_server.py` as subprocesses in an isolated temp HOME (fixture quotes, urllib shim for network errors). Covers empty first-run, SKILL.md CRUD/alerts/brief/JSON, invalid tickers, weekend/holiday skip, and MCP `initialize` / `tools/list` / core `tools/call`. CI runs it on every PR and push.
- **Docs: copy-paste first-run recipes.** README / `SKILL.md` no longer show `init` then `init --preset` (file exists) or `init --preset mega-cap-tech` then `add AAPL`/`add NVDA` (already on the list). Preset recipes use `update --append`. MCP `watchlist_add` prints the same network-outage WARN as the CLI instead of adding silently. `watchlist add` rejects ill-formed symbols (`ABCDEF`, `TOOLONGX`) before the Yahoo/fixture lookup.
- **Glama Docker listing.** Repo-root `Dockerfile` (`python:3.12-slim`, no pip deps, `ENTRYPOINT` the stdio MCP server), `.dockerignore`, and `glama.json` (`maintainers: eli-alvarado`). `initialize` / `tools/list` stay catalog-only (no quote fetch). CI builds the image and pipes those two NDJSON requests into `docker run -i --network none`.
- **MCP stdio framing.** `scripts/mcp_server.py` writes compact newline-delimited JSON (one JSON-RPC message per line), matching the MCP stdio spec. It no longer replies with LSP-style `Content-Length` headers. Reads still accept header-framed requests from older clients. Stdout is protocol-only; prints go to stderr.
- **Plugin 0.6.0 — stdio MCP server.** `scripts/mcp_server.py` is JSON-RPC over stdio (stdlib only, no API key). Tools: `get_quotes`, `watchlist_list` / `watchlist_add` / `watchlist_remove`, `run_alerts`, `morning_brief`, `market_status`, `movers`, `gappers`. Declared in `.claude-plugin/plugin.json` `mcpServers` with `${CLAUDE_PLUGIN_ROOT}`. Registry files: `smithery.yaml`, `server.json`. README has Claude Desktop / Cursor / Codex config snippets.
- **`movers` / `gappers`.** `python3 scripts/movers.py` ranks the list by last vs prior close. `python3 scripts/gappers.py --threshold 2` lists open-vs-prior-close gaps (same default as `gap_up` / `gap_down`). Fixture-tested; honor `$WATCHLIST_FIXTURE`.
- **README:** plugin install at the top (`/plugin marketplace add eli-alvarado/us-watchlist-alerts` then `/plugin install us-watchlist-alerts@us-watchlist-alerts`); **Try these prompts**; FAQ for API key, delay, never trades, runs-when-closed, ChatGPT/Grok Bot.
- **CI:** `python3 scripts/validate_plugin.py` checks marketplace/plugin JSON against the official schema shape (Claude CLI is not required). Plugin version **0.6.0**.

- **Ticker check on `watchlist add`.** `add` looks the symbol up on the Yahoo chart (same default quote path). Unknown tickers are rejected with a short message. `--no-verify` / `WATCHLIST_NO_VERIFY=1` skips the check for offline use. A network/provider outage prints a WARN and **adds the ticker anyway**. `--fixture` / `WATCHLIST_FIXTURE` verifies against sample quotes instead of the network.
- **Watchlist presets.** `watchlist.py init --list-presets` and `init --preset mega-cap-tech|index-etfs|sector-etfs|dividend-staples` seed a tagged symbol list (no fixture-era price levels). The bundled sample fixture’s `_default` alias (AAPL) covers preset symbols so sample/fixture mode still quotes them.
- **First-run e2e tests.** `tests/test_first_run.py` runs every documented `python3 scripts/…` command from README and `SKILL.md` in a temp HOME (fixture data, no network), from several working directories, and fails if the docs mention a command or flag the CLI does not implement.

- **Installed skill cwd uses the project watchlist.** If cwd is inside `.claude/skills/<name>` or `.agents/skills/<name>` (including `scripts/`), path resolution walks up to the project root and uses that `watchlist.json` — the same file as `cd` to the project. `watchlist.py init` / `add` / `list` print `using <path>`.
- **`alerts.py` prints `error:` and exits 1** when the alert-state directory is not writable (no traceback). **`brief.py`** treats a total quote outage like `alerts.py` (`ERROR no quotes (N/N failed)`, exit 3). A watchlist whose root key is `watchlist` (or anything other than `tickers`) errors instead of looking empty.
- **`quickstart.py` never writes `watchlist.json`.** The fixture demo reads the bundled example in place (temp state file). `--live` uses the user's real list and prints the `init` hint if it is missing.
- **Stable watchlist location.** Default is `$WATCHLIST_FILE`, else `./watchlist.json` in a project directory, else `~/.config/us-watchlist-alerts/watchlist.json` (Windows: `%APPDATA%\us-watchlist-alerts\`). Shared by all three skills. Leftover in-skill `watchlist.json` is migrated. `npx skills add` reinstall can no longer delete the list. `schedule.py` (cron and Windows Task Scheduler) uses that data dir as the working directory, not the skill folder.
- **Daily-event de-dupe keys on the session date of the data shown**, not the wall-clock calendar date. Pre-open / overnight last-close runs do not re-fire yesterday's alerts as "today." Messages say `on YYYY-MM-DD` when that date is not the calendar day.
- **`WATCHLIST_PROVIDER` honored** by `alerts.py` / `brief.py` / `chart.py`. A total quote outage prints `ERROR no quotes (N/N failed)` and exits 3 instead of looking like "no new alerts". Empty watchlist prints an add hint. Unknown tickers raise a short `unknown symbol` message (Alpaca hint only for network/rate-limit failures).
- **Friendly CLI errors:** `watchlist.py` / `chart.py` print one-line `error:` messages (no traceback); YAML-without-PyYAML cleans the `.tmp`; `update` of a missing ticker says "not on watchlist"; `save()` creates parent dirs. `schedule.py` merges keys into an existing `.env` and `shlex.quote`s values.
- **`--now` accepts a trailing `Z`** on Python 3.10 and rejects garbage without a traceback. `market_calendar.py` / `indicators.py` / `bundle_skills.py --help` are safe (the bundler no longer runs on `--help`).
- Skill SKILL.md files use GitHub URLs (or sibling paths) for README / LIMITATIONS / HEARTBEAT, which are not copied by `npx skills add`. `python3` throughout. SMA windows with too little history are omitted. `added`/`updated` use the ET date. `.quickstart_state.json` is gitignored. README says 26 alert types + 1 alias.
- **`watchlist.py init` is empty by default.** A first `add NVDA` no longer hits "already on watchlist", and a first live alerts run no longer fires fixture-era levels like AAPL target $250. `init --example` copies the sample book and prints that it is sample data. `--empty` still works. `quickstart.py` still loads the sample for the fixture demo.
- README: section on using the skills in ChatGPT, Grok Bot, or other chat agents. `WATCHLIST_FIXTURE` / `WATCHLIST_NO_VERIFY` env vars documented.

## 0.5.0 — 2026-10-16

Price charts plus the post-0.4.1 hardening that had not been tagged yet. Still no auto-trade.

- **`scripts/chart.py`:** `python3 scripts/chart.py AAPL` prints a stdlib sparkline + ASCII grid with SMA overlays and watchlist levels (stop / entry / targets / `price_above` / `price_below`). `--style line|candle`. `--out ticker.png` writes a PNG when matplotlib is installed (not a CI dep); otherwise it writes a `.txt`. Wired into `watchlist-brief`.
- **JSON brief (#21):** `brief.py --format markdown|json` (closes #11). Authored by YongxinFu.
- **Always-on weekday alerts (#24):** `python3 scripts/schedule.py` (or `python3 scripts/quickstart.py schedule`) installs cron every 5 minutes Mon–Fri on macOS/Linux, or prints a Task Scheduler command on Windows. `--dry-run` / `uninstall`. Requires a notify sink and sends one test ping. `alerts.py` still stays silent on holidays and empty checks. GitHub Actions option: `examples/alerts-cron.yml` on a private fork — not this public sample.
- Windows (#23): `pip install tzdata` is documented in Quick start, Install, FAQ, and CONTRIBUTING. `market_calendar.py` still raises that hint on `ZoneInfoNotFoundError`. Not a Linux CI / `requirements.txt` dependency.
- `examples/watchlist.yaml` `extra_closures` is `[]` again (#22). 2026-11-04 is a regular NYSE session; copying that sample would have muted alerts that day.
- **Live snapshot never writes `main` (#19).** `.github/workflows/live.yml` publishes dated `docs/live/YYYY-MM-DD.md` to the [`live-snapshots`](https://github.com/eli-alvarado/us-watchlist-alerts/tree/live-snapshots/docs/live) branch and the job summary. `scripts/publish_live_snapshot.sh` refuses `main` / `master` / the remote default. The 2026-10-15 file that github-actions[bot] pushed to main (`b236a62`) was the violation this closes. CI and label-good-first do not push.

## 0.4.1 — 2026-10-16

After-hours `prev_close` and weekday wording.

- **Yahoo 1d after ~20:00 ET:** the chart keeps today’s timestamp with `close: None`. `_aligned_ohlcv` now drops that timestamp with the null close, so `prev_close` is yesterday (NVDA $221.30 on 2026-10-15) not two sessions ago ($228.52). `previousClose` that has rolled onto last is ignored when bars disagree.
- **Docs:** `docs/live/2026-10-15.md` uses Thursday last vs Wednesday prior close (same as README ~18:45 ET and the heartbeat replay). The original 20:09 ET Action write is footnoted. Live Action copy says **weekday**, not daily.
- README install notes from Unreleased 0.4.0: Claude Code needs `-a claude-code`; Cursor / Codex / Gemini CLI use `-a cursor` / `-a codex` / `-a gemini-cli`. `watchlist.py init --empty` starts a live book.

## 0.4.0 — 2026-10-15

Pre-launch hardening. Still no auto-trade.

- **Fresh-install friction:** `watchlist.py init` copies the bundled example. `--file` works after the subcommand (`add AAPL --file swing.json`). `alerts.py` / `brief.py` print a hint instead of a silent empty run when the watchlist file is missing. `scripts/quickstart.py` is a one-command fixture demo after `npx skills add`. Offline `examples/quotes-fixture.json` ships inside each skill folder.
- **Hero GIF** (`docs/hero.gif`, ~15s, labeled fixture / replayed) plus a How-it-works mermaid and FAQ (cost, never trades, privacy, data sources). [SECURITY.md](SECURITY.md) covers API keys and notify URLs.
- **Scheduled live snapshot** (`.github/workflows/live.yml`): sample watchlist on weekdays, session-aware, no secrets. Job summary every run; **at most one** `docs/live/YYYY-MM-DD.md` commit per ET trading day.
- README SEO: title and lede use “US stock watchlist”, “price alerts”, “Claude Code / Cursor / Codex”, “no API key”, “NYSE”.
- Heartbeat framing from Unreleased: same 3 important moves; 58 duplicate pings avoided.

## 0.3.3 — 2026-10-15

- **Opt-in session extremes:** `intraday_low_pct` / `intraday_high_pct` / alias `intraday_extreme_pct` fire on session low or high vs prior close. Default `pct_change_*` remains last vs prior close (a recovered low does not fire). Docs say this plainly.
- **Heartbeat replay demo** (`docs/demo/heartbeat/`): replayed Yahoo 15-minute bars for 2026-10-15. Same rules every tick: **3 alerts with the skill, 61 without** (no latch, no weekend skip). README with-vs-without now leads with this.

## 0.3.2 — 2026-10-15

First-run friction: install, after-hours, earnings/IV.

- **`npx skills add` ships `scripts/`** (and holiday data + example watchlist) inside each skill folder, so the one-liner is enough to run `quotes.py` / `alerts.py` without a separate clone.
- **After-hours last-close mode:** on a trading day outside `settings.sessions`, evaluate the last regular close and print `market closed, showing last regular close`. Weekends and full-day holidays stay skipped (with the next session date). `--force-session` is no longer required after the bell.
- **Earnings / ATM IV:** Yahoo crumb from `fc.yahoo.com` + quote HTML (browser UA), then Nasdaq analyst `earnings-date` as a key-free fallback. IV tries Yahoo options (crumb) then yfinance if installed. Failures set `earnings_error` / `iv_error` (one line, no raw JSON dump) instead of inventing values. Live 2026-10-15 after hours: AAPL/NVDA earnings + ATM IV via crumb; Nasdaq agreed when Yahoo layers were forced off.

## 0.3.1 — 2026-10-15

Live Yahoo path: do not treat `chartPreviousClose` as yesterday's close (it is the print before the chart range, so a 1y chart produced fake +16–37% daily moves). `prev_close` is now `previousClose` / `regularMarketPreviousClose`, else the prior daily bar. `as_of` uses `regularMarketTime` when present. quoteSummary / options attach a Yahoo crumb + cookies when Yahoo will mint one (those endpoints 401 without it).

## 0.3.0 — 2026-10-15

Alert delivery, ATM IV / intraday-range rules, and a cheaper official calendar.

- **Notify sinks:** `scripts/notify.py` plus `alerts.py --notify`. Env `WATCHLIST_NOTIFY=webhook,slack,ntfy,desktop,file`. JSON webhook (`WATCHLIST_WEBHOOK_URL`), Slack incoming webhook (`SLACK_WEBHOOK_URL`), ntfy (`NTFY_TOPIC` / `NTFY_URL` / `NTFY_TOKEN`), Linux `notify-send`, JSONL file (`WATCHLIST_NOTIFY_FILE`). Empty, skipped, and `--dry-run` runs do not deliver. A sink failure is a `WARN`, not a crash. Still never places trades.
- **ATM IV alerts:** `iv_above` / `iv_below` use unofficial Yahoo `v7/finance/options` nearest-expiry ATM call/put IV (percent). Fetched only for tickers that have those rules, skipped when IV is missing or zero. No IV rank, unusual-options flow, or Black-Scholes.
- **Intraday range:** `intraday_range_pct` fires from provider `day_high` / `day_low` only — never invented from daily closes.
- **Calendar disk cache:** Alpaca `/v2/calendar` is stored in `.nyse_calendar_cache.json` (override `NYSE_CALENDAR_CACHE`) for the ET day so HEARTBEAT ticks do not hit the API every 15 minutes. Same-year stale cache is reused if today's fetch fails.
- Demo GIF refreshed to show `NOTIFY file`. Multi-watchlist profiles documented.

## 0.2.0 — 2026-10-15

Make the heartbeat loop trustworthy: closures, earnings without yfinance, official data when keyed.

- **Unscheduled closures:** `data/holidays_overrides.json` ships known NYSE mourning/weather days (incomplete on purpose). Still overridable via `NYSE_EXTRA_CLOSURES` / `settings.extra_closures`. With Alpaca keys, `alerts.py` / `brief.py` overlay the official Trading API calendar so missing weekdays are treated as closed.
- **Earnings without yfinance:** after a quote is fetched, dates are filled from Yahoo `calendarEvents` (stdlib), then Finnhub earnings calendar, then Alpha Vantage `EARNINGS_CALENDAR`. yfinance remains first if it already set the field.
- **Official quote path:** when Alpaca keys are set, `auto` tries Alpaca first (snapshot **and** daily bars, so MA/RSI/52-week rules work). Finnhub now pulls candles for history too.
- **Robust HTTP:** retries on 429/5xx with backoff; `QuoteError` includes provider, HTTP status, and a hint. `WATCHLIST_HTTP_TIMEOUT` is configurable.
- **Stale quotes:** `--stale-after` / `WATCHLIST_STALE_AFTER` / `settings.stale_after_seconds` (default 900s) warn during the regular session when `as_of` is too old.

## 0.1.0 — 2026-10-15

Initial skills, stdlib scripts, fixture tests, CI on Python 3.10–3.13, README comparison and limitations.
