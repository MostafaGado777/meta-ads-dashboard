from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from .config import get_settings
from .db import SessionLocal
from .sync_service import SyncService

settings = get_settings()


def start_scheduler() -> BackgroundScheduler:
    service = SyncService()
    scheduler = BackgroundScheduler(timezone="UTC")
    minute, hour, day, month, dow = settings.sync_cron.split(" ")

    def _job():
        db: Session = SessionLocal()
        try:
            service.sync_accounts(db)
        finally:
            db.close()

    scheduler.add_job(_job, "cron", minute=minute, hour=hour, day=day, month=month, day_of_week=dow)
    scheduler.start()
    return scheduler
