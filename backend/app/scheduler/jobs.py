"""APScheduler job definitions. Module 7's dose reminders are the only
real job for now (sepsis risk scoring and a general health check are
Module 2/10's own future work - see the TODOs below); every job function
takes (db, now) so a test can call it with a fixed clock instead of
waiting on a real one.

Belongs to: shared infrastructure (app/scheduler) - calls into Module 7
(dose reminders); will also call Module 2 (sepsis scoring) once that
module exists, so isn't owned by any single module.
"""

import logging
from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.db.session import SessionLocal
from app.modules.m07_patient_portal.services.reminders import (
    generate_due_doses,
    mark_missed_doses,
    notify_due_doses,
)

logger = logging.getLogger("app.scheduler")

REMINDER_JOB_INTERVAL_MINUTES = 5


def run_reminder_jobs(now: datetime | None = None) -> None:
    """Runs all three dose-reminder steps against a fresh session - this
    is what APScheduler calls every 5 minutes, and what the CLI/tests
    call directly with a fixed `now`."""
    when = now or datetime.now(UTC)
    db = SessionLocal()
    try:
        created = generate_due_doses(db, when)
        notified = notify_due_doses(db, when)
        missed = mark_missed_doses(db, when)
        logger.info(
            "reminder job: created=%d notified=%d missed=%d (now=%s)", created, notified, missed, when
        )
    finally:
        db.close()


def schedule_jobs(scheduler: AsyncIOScheduler) -> None:
    scheduler.add_job(
        run_reminder_jobs, IntervalTrigger(minutes=REMINDER_JOB_INTERVAL_MINUTES),
        id="portal_reminders", replace_existing=True,
    )


def score_all_patients_job():
    """TODO: Module 2 - rescore every admitted patient's sepsis risk on a
    schedule, independent of a new reading arriving."""


def health_check_job():
    """TODO: Module 10 - periodic system-health snapshot (data arrival
    rate, external service status, last model run time)."""
