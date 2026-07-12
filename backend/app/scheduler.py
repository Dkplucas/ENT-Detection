import os
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from sqlalchemy import create_engine
from fastapi import FastAPI
from .services import run_collectors, assess_pending
from .config import settings

logger = logging.getLogger(__name__)


def setup_scheduler(app: FastAPI) -> None:
    if not settings.schedule_enabled:
        logger.info('Scheduler disabled via SCHEDULE_ENABLED=false')
        return

    try:
        # Use same database as app
        engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})

        job_stores = {
            'default': SQLAlchemyJobStore(engine=engine, tablename='apscheduler_jobs')
        }

        scheduler = BackgroundScheduler(
            jobstores=job_stores,
            job_defaults={'coalesce': True, 'max_instances': 1},
        )

        scheduler.add_job(
            run_collectors,
            'interval',
            minutes=15,
            id='collect_job',
            name='Social media collection job',
            replace_existing=True
        )
        scheduler.add_job(
            assess_pending,
            'interval',
            minutes=20,
            id='assess_job',
            name='Assessment job',
            replace_existing=True
        )

        scheduler.start()
        app.state.scheduler = scheduler
        logger.info('APScheduler started with persistent job store')
    except Exception as e:
        logger.error(f'Failed to start scheduler: {e}', exc_info=True)
        raise
