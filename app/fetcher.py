"""Thin wrapper around psxdata's RealtimeScraper.

PSX's live trading-board feed gives a snapshot per symbol: current price and
CUMULATIVE volume for the day (not a per-tick delta). We poll this snapshot
frequently and let app.aggregator turn the stream of snapshots into proper
30-second OHLCV bars.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import NamedTuple

from psxdata.scrapers.realtime import RealtimeScraper

logger = logging.getLogger(__name__)

_scraper = RealtimeScraper()


class Tick(NamedTuple):
    symbol: str
    price: float
    cum_volume: int
    ts: datetime


def fetch_snapshot(symbols: set[str], market: str = "REG", board: str = "main") -> list[Tick]:
    """Fetch the current trading-board snapshot, filtered to `symbols`.

    Returns one Tick per symbol that is currently trading and in `symbols`.
    Symbols with no trades yet today (or delisted/mistyped tickers) are
    simply absent from the result -- callers should not assume every
    requested symbol comes back on every call.

    NOTE: PSX's live trading-board endpoint does NOT return a "current"
    price column -- it returns `ldcp` (last day close price) and `change`
    (the price movement since ldcp). The current traded price is:
        current_price = ldcp + change
    Verified against `offer_price` on a live row (ldcp=318.22, change=-1.92
    -> 316.30, which matched offer_price exactly).
    """
    try:
        df = _scraper.fetch(market=market, board=board)
    except Exception:
        logger.exception("PSX snapshot fetch failed (market=%s board=%s)", market, board)
        return []

    if df.empty:
        return []

    now = datetime.now()
    ticks: list[Tick] = []
    for _, row in df.iterrows():
        sym = row.get("symbol")
        if sym not in symbols:
            continue
        ldcp = row.get("ldcp")
        change = row.get("change")
        volume = row.get("volume")
        if ldcp is None or change is None or volume is None:
            continue
        try:
            price = float(ldcp) + float(change)
            ticks.append(Tick(symbol=sym, price=price, cum_volume=int(volume), ts=now))
        except (TypeError, ValueError):
            logger.warning("Skipping unparseable row for %s: %r", sym, row)
            continue

    missing = symbols - {t.symbol for t in ticks}
    if missing:
        logger.debug("No snapshot data this poll for: %s", ", ".join(sorted(missing)))

    return ticks