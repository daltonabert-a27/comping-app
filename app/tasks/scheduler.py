"""
Background scheduler for recurring jobs (daily alerts, syncing, etc.).
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
from app.config import get_settings
from app.tasks.jobs import daily_alert_check
import logging

logger = logging.getLogger(__name__)

def init_scheduler():
    """Initialize and start the background scheduler."""
    settings = get_settings()
    
    if not settings.SCHEDULER_ENABLED:
        logger.info("Scheduler is disabled.")
        return None
    
    scheduler = BackgroundScheduler(timezone=settings.SCHEDULER_TIMEZONE)
    
    # Daily alerts job: run at 8 AM every day
    scheduler.add_job(
        daily_alert_check,
        CronTrigger(hour=8, minute=0, timezone=settings.SCHEDULER_TIMEZONE),
        id="daily_alerts",
        name="Daily Alert Check",
        replace_existing=True,
    )
    
    scheduler.start()
    logger.info("Scheduler started.")
    return scheduler
