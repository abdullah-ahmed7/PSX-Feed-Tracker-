"""One CSV per symbol per day, appended to as each 30-second bar is finalized.

File layout: data/exports/{SYMBOL}/{SYMBOL}_{YYYY-MM-DD}.csv
"""

from __future__ import annotations

import csv
from pathlib import Path

from app.models import RateMinute

EXPORT_DIR = Path(__file__).resolve().parent.parent / "data" / "exports"
FIELDNAMES = ["timestamp", "open", "high", "low", "close", "volume"]


def _csv_path(symbol: str, day: str) -> Path:
    symbol_dir = EXPORT_DIR / symbol
    symbol_dir.mkdir(parents=True, exist_ok=True)
    return symbol_dir / f"{symbol}_{day}.csv"


def append_bar_to_csv(bar: RateMinute) -> None:
    day = bar.timestamp.strftime("%Y-%m-%d")
    path = _csv_path(bar.symbol, day)
    write_header = not path.exists()

    with path.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if write_header:
            writer.writeheader()
        writer.writerow(
            {
                "timestamp": bar.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
            }
        )
