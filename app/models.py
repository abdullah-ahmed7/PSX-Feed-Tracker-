from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class RateMinute(Base):
    """One OHLCV bar for one symbol for one 30-second interval.

    Table/class name kept as "rates_minute"/RateMinute for backward
    compatibility with existing databases; each row now represents a
    30-second bar rather than a full minute.
    """

    __tablename__ = "rates_minute"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)  # bar start
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    __table_args__ = (
        Index("ix_rates_minute_symbol_ts", "symbol", "timestamp", unique=True),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<RateMinute {self.symbol} {self.timestamp} "
            f"O:{self.open} H:{self.high} L:{self.low} C:{self.close} V:{self.volume}>"
        )
