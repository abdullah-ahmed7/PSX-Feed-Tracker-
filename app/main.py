from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import date, datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.csv_export import EXPORT_DIR
from app.db import get_session, init_db
from app.models import RateMinute
from app.scheduler import start_scheduler, stop_scheduler
from app.symbols import get_symbols

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="PSX KSE-100 Tracker", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "symbols_tracked": len(get_symbols())}


@app.get("/rates/latest")
def latest_rates(session: Session = Depends(get_session)):
    """Most recent bar for every symbol."""
    symbols = get_symbols()
    results = {}
    for symbol in symbols:
        stmt = (
            select(RateMinute)
            .where(RateMinute.symbol == symbol)
            .order_by(RateMinute.timestamp.desc())
            .limit(1)
        )
        bar = session.execute(stmt).scalar_one_or_none()
        if bar:
            results[symbol] = {
                "timestamp": bar.timestamp.isoformat(),
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
            }
    return results


@app.get("/rates/{symbol}")
def rates_for_symbol(
    symbol: str,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = 500,
    session: Session = Depends(get_session),
):
    """Time series of 30-second bars for one symbol, optionally bounded by start/end."""
    stmt = select(RateMinute).where(RateMinute.symbol == symbol)
    if start:
        stmt = stmt.where(RateMinute.timestamp >= start)
    if end:
        stmt = stmt.where(RateMinute.timestamp <= end)
    stmt = stmt.order_by(RateMinute.timestamp.desc()).limit(limit)

    bars = session.execute(stmt).scalars().all()
    if not bars:
        raise HTTPException(status_code=404, detail=f"No data for symbol '{symbol}'")

    return [
        {
            "timestamp": b.timestamp.isoformat(),
            "open": b.open,
            "high": b.high,
            "low": b.low,
            "close": b.close,
            "volume": b.volume,
        }
        for b in reversed(bars)
    ]


@app.get("/export/csv/{symbol}")
def export_csv(symbol: str, day: date | None = None):
    """Download the daily CSV for a symbol (defaults to today)."""
    target_day = (day or date.today()).strftime("%Y-%m-%d")
    path = EXPORT_DIR / symbol / f"{symbol}_{target_day}.csv"
    if not path.exists():
        raise HTTPException(
            status_code=404, detail=f"No CSV for {symbol} on {target_day}"
        )
    return FileResponse(path, media_type="text/csv", filename=path.name)
