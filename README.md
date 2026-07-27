# PSX KSE-100 Tracker

Polls PSX's live trading board every 5 seconds, rolls ticks into 30-second
OHLCV bars, stores them in SQLite, and appends each bar to a daily
per-symbol CSV.

## How it works

1. `app/fetcher.py` hits PSX's live trading-board feed (via the `psxdata`
   library) every 5s and grabs current price + cumulative day volume for
   your symbols.
2. `app/aggregator.py` buffers those ticks in memory. Every 30 seconds
   (at :00 and :30 of each minute) it turns the buffer into one OHLCV bar
   per symbol:
   - open = first tick's price, high/low = max/min, close = last tick's price
   - volume = cumulative volume now minus cumulative volume at the start of
     that 30-second bar
3. Each bar is written to SQLite (`rates_minute` table) and appended to
   `data/exports/{SYMBOL}/{SYMBOL}_{YYYY-MM-DD}.csv`.
4. FastAPI exposes the data over HTTP.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Paste your KSE-100 ticker list into `app/symbols.py` (`KSE100_SYMBOLS = [...]`),
or point `load_from_csv()` at a CSV if the list is easier to keep there.

## Run

```bash
uvicorn app.main:app --reload
```

This starts the API **and** the background scheduler in the same process —
no separate cron job needed. Leave it running during PSX trading hours.

## Endpoints

- `GET /health` — confirms the app is up and how many symbols are tracked
- `GET /rates/latest` — most recent bar for every tracked symbol
- `GET /rates/{symbol}?start=...&end=...&limit=500` — time series for one symbol
- `GET /export/csv/{symbol}?day=YYYY-MM-DD` — download that day's CSV (defaults to today)

Interactive docs at `http://127.0.0.1:8000/docs` once it's running.

## Notes / things to keep in mind

- **Trading hours only.** PSX's board only has live data during market
  hours. Outside those hours the fetcher will just return empty snapshots
  — harmless, but no point running it 24/7 unless you want to confirm that.
- **Symbols with no trades yet** on a given day won't appear in a snapshot
  at all; this is expected, not a bug.
- **First bar of the day** for each symbol uses that day's first tick's
  cumulative volume as the baseline, so the very first bar's volume
  number may look artificially low (or occasionally 0) until a second
  snapshot comes in. This settles from the second bar onward.
- **Rate limiting.** `psxdata` already rate-limits itself (2 req/s) and
  retries on failure. Polling every 5s is well within that.
- **Bar granularity.** Bars are now 30 seconds instead of a full minute
  (`BAR_INTERVAL_SECONDS` in `app/aggregator.py`), with roughly 6 ticks
  feeding each bar since polling runs every 5s. If you want a different
  bar size, change `BAR_INTERVAL_SECONDS` and the `CronTrigger(second=...)`
  line in `app/scheduler.py` to match (they must agree, and the interval
  must divide 60 evenly).
- **SQLite file** lives at `psx_tracker.db` in the project root; safe to
  delete to start fresh (you'll lose history, so back it up first if you
  care about it).
