import asyncio
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.database import SessionLocal
from app.services.orchestration import LeadOrchestrator

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def _run_followups_job() -> None:
    db = SessionLocal()
    try:
        orchestrator = LeadOrchestrator()
        sent = asyncio.run(orchestrator.run_followups(db))
        logger.info('Scheduled follow-up job finished. sent=%s', sent)
    finally:
        db.close()


def start_scheduler() -> None:
    scheduler.add_job(_run_followups_job, 'interval', hours=24, id='followup_job', replace_existing=True)
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
