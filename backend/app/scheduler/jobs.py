"""APScheduler job definitions:

- run_reminder_jobs (Module 7): dose reminders every 5 minutes.
- score_all_patients_job (Module 2): every 5 minutes, and once at startup,
  scores any admitted patient whose newest reading is newer than their
  newest risk score (e.g. readings seeded by a script, or saved while
  scoring was briefly unavailable), so no reading is left unscored.
- health_check_job (Module 10): every minute, measures database latency
  for the admin panel's system health card.

Every job opens its own session; reminder steps take (db, now) so a test
can call them with a fixed clock.

Belongs to: shared infrastructure (app/scheduler) - calls into Modules 2,
7 and 10, so isn't owned by any single module.
"""

import logging
import time
from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import text

from app.db.session import SessionLocal
from app.modules.m07_patient_portal.services.reminders import (
    generate_due_doses,
    mark_missed_doses,
    notify_due_doses,
)

logger = logging.getLogger("app.scheduler")

REMINDER_JOB_INTERVAL_MINUTES = 5
SCORING_SWEEP_MINUTES = 5

last_health: dict = {"database_ms": None, "checked_at": None, "ok": None}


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


def score_all_patients_job() -> int:
    """Score every admitted patient whose readings are newer than their
    latest risk score. Returns how many were scored."""
    from app.modules.m02_sepsis_prediction.services.scoring import (
        score_and_alert,
        stale_patient_ids,
    )

    scored = 0
    with SessionLocal() as db:
        for patient_id in stale_patient_ids(db):
            try:
                if score_and_alert(db, patient_id) is not None:
                    scored += 1
            except Exception:  # noqa: BLE001 - one patient's failure must not stop the sweep
                db.rollback()
                logger.exception("scoring sweep failed for patient %s", patient_id)
    if scored:
        logger.info("scoring sweep scored %d patient(s)", scored)
    return scored


def health_check_job() -> None:
    started = time.perf_counter()
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        last_health.update(ok=True, database_ms=round((time.perf_counter() - started) * 1000, 2))
    except Exception:  # noqa: BLE001
        logger.exception("health check: database unreachable")
        last_health.update(ok=False, database_ms=None)
    last_health["checked_at"] = datetime.now(UTC).isoformat()


def schedule_jobs(scheduler: AsyncIOScheduler) -> None:
    scheduler.add_job(
        run_reminder_jobs, IntervalTrigger(minutes=REMINDER_JOB_INTERVAL_MINUTES),
        id="portal_reminders", replace_existing=True,
    )
    scheduler.add_job(
        score_all_patients_job, IntervalTrigger(minutes=SCORING_SWEEP_MINUTES),
        id="score_all_patients", replace_existing=True, max_instances=1, coalesce=True,
        next_run_time=datetime.now(UTC),  # also once at startup
    )
    scheduler.add_job(
        health_check_job, IntervalTrigger(minutes=1),
        id="health_check", replace_existing=True, max_instances=1, coalesce=True,
    )
