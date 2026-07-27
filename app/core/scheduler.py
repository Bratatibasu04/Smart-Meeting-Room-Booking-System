"""
APScheduler configuration for automated room management tasks.

Jobs:
  1. release_ended_meetings  — runs every minute; deactivates bookings whose
                               end_time has passed for the current day.
  2. daily_cleanup           — runs at 06:00 AM every day; preserves history
                               by marking previous-day bookings as inactive
                               rather than deleting them.
"""
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import settings

logger = logging.getLogger(__name__)

_scheduler = BackgroundScheduler(timezone="UTC")


# ---------------------------------------------------------------------------
# Job functions
# ---------------------------------------------------------------------------

def release_ended_meetings() -> None:
    """Deactivate bookings whose end_time has passed for today."""
    # Lazy imports avoid circular dependency issues at module load time
    from datetime import date, datetime
    from app.database.database import SessionLocal
    from app.repositories.booking_repository import BookingRepository

    db = SessionLocal()
    try:
        repo = BookingRepository(db)
        today = date.today().isoformat()
        current_time = datetime.now().strftime("%H:%M")
        count = repo.deactivate_ended_bookings(today, current_time)
        if count:
            logger.info("Scheduler: released %d ended meeting(s)", count)
    except Exception as exc:
        logger.error("Scheduler error in release_ended_meetings: %s", exc)
    finally:
        db.close()


def daily_cleanup() -> None:
    """
    Daily 6 AM job: deactivate all active bookings from previous days.
    Booking records are retained in the database for historical reference.
    """
    from datetime import date
    from app.database.database import SessionLocal
    from app.repositories.booking_repository import BookingRepository

    db = SessionLocal()
    try:
        repo = BookingRepository(db)
        today = date.today().isoformat()
        count = repo.deactivate_past_bookings(today)
        logger.info("Daily cleanup: deactivated %d past booking(s)", count)
    except Exception as exc:
        logger.error("Scheduler error in daily_cleanup: %s", exc)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Start / Stop
# ---------------------------------------------------------------------------

def start_scheduler() -> None:
    """Register jobs and start the background scheduler."""
    _scheduler.add_job(
        release_ended_meetings,
        IntervalTrigger(minutes=settings.AUTO_RELEASE_INTERVAL_MINUTES),
        id="release_ended_meetings",
        replace_existing=True,
    )
    _scheduler.add_job(
        daily_cleanup,
        CronTrigger(hour=settings.CLEANUP_HOUR, minute=0),
        id="daily_cleanup",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(
        "Scheduler started — release interval: %d min, daily cleanup at %02d:00",
        settings.AUTO_RELEASE_INTERVAL_MINUTES,
        settings.CLEANUP_HOUR,
    )


def stop_scheduler() -> None:
    """Gracefully shut down the background scheduler."""
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
