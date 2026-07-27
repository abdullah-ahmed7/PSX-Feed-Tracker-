from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.aggregator import BAR_INTERVAL_SECONDS, collect_tick_job, finalize_bar_job
from app.symbols import get_symbols

logger = logging.getLogger(__name__)

TICK_POLL_SECONDS = 5  # how often we hit PSX for a snapshot

scheduler = BackgroundScheduler()


def start_scheduler() -> BackgroundScheduler:
    symbols = set(get_symbols())

    scheduler.add_job(
        collect_tick_job,
        trigger=IntervalTrigger(seconds=TICK_POLL_SECONDS),
        args=[symbols],
        id="collect_ticks",
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        finalize_bar_job,
        trigger=CronTrigger(second="0,30"),  # fires at :00 and :30 of every minute
        id="finalize_bar",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    logger.info(
        "Scheduler started: polling every %ds, finalizing bars every %ds for %d symbols",
        TICK_POLL_SECONDS,
        BAR_INTERVAL_SECONDS,
        len(symbols),
    )
    return scheduler


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
