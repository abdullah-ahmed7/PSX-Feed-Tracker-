
from __future__ import annotations

import logging
import threading
from collections import defaultdict
from datetime import datetime

from app.fetcher import Tick, fetch_snapshot
from app.csv_export import append_bar_to_csv
from app.db import SessionLocal
from app.models import RateMinute

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_buffer: dict[str, list[Tick]] = defaultdict(list)
_last_cum_volume: dict[str, int] = {}


def collect_tick_job(symbols: set[str]) -> None:
    """Poll PSX once and append the result to the in-memory buffer."""
    ticks = fetch_snapshot(symbols)
    if not ticks:
        return
    with _lock:
        for t in ticks:
            _buffer[t.symbol].append(t)
    logger.debug("Collected %d ticks", len(ticks))


BAR_INTERVAL_SECONDS = 30


def _bar_start(ts: datetime) -> datetime:
    """Floor a timestamp to the start of its 30-second bucket (:00 or :30)."""
    floored_second = (ts.second // BAR_INTERVAL_SECONDS) * BAR_INTERVAL_SECONDS
    return ts.replace(second=floored_second, microsecond=0)


def finalize_bar_job() -> None:
    """Turn whatever is in the buffer into OHLCV bars and persist them."""
    with _lock:
        if not _buffer:
            logger.debug("No ticks buffered this bar -- nothing to finalize")
            return
        buffer_snapshot = dict(_buffer)
        _buffer.clear()

    bar_ts = _bar_start(datetime.now())
    session = SessionLocal()
    try:
        for symbol, ticks in buffer_snapshot.items():
            if not ticks:
                continue
            prices = [t.price for t in ticks]
            last_cum_vol = ticks[-1].cum_volume
            prev_cum_vol = _last_cum_volume.get(symbol, ticks[0].cum_volume)
            bar_volume = last_cum_vol - prev_cum_vol
            if bar_volume < 0:
                # Day rollover or feed reset -- don't trust a negative delta
                bar_volume = 0
            _last_cum_volume[symbol] = last_cum_vol

            bar = RateMinute(
                symbol=symbol,
                timestamp=bar_ts,
                open=prices[0],
                high=max(prices),
                low=min(prices),
                close=prices[-1],
                volume=bar_volume,
            )
            session.add(bar)
            append_bar_to_csv(bar)

        session.commit()
        logger.info("Finalized %d 30s bars for %s", len(buffer_snapshot), bar_ts)
    except Exception:
        session.rollback()
        logger.exception("Failed to finalize bars for %s", bar_ts)
        raise
    finally:
        session.close()
