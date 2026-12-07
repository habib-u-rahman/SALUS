"""APScheduler job definitions: periodic sepsis risk scoring, dose reminders, and health checks.

Belongs to: shared infrastructure (app/scheduler) - calls into Module 2
(sepsis scoring), Module 7 (dose reminders), and reports on overall
system health, so it isn't owned by any single module.
"""

def schedule_jobs(scheduler):
    pass


def score_all_patients_job():
    pass


def send_due_reminders_job():
    pass


def health_check_job():
    pass
