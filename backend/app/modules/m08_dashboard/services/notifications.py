"""Emails every doctor who may see a patient (ward, attending, or explicit
assignment) when a new sepsis alert is raised for them, so an alert is
noticed even when nobody has the dashboard open. Uses the Module 9 email
service: with no SMTP server configured (development), the message is
written to the server log instead.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import html
import logging

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.m08_dashboard.services.access import doctors_for_patient
from app.modules.m09_auth_rbac.services.email import send_email

logger = logging.getLogger(__name__)


def notify_alert_raised(db: Session, patient, alert) -> int:
    """Send the alert email to every active doctor who may see this
    patient (ward, attending, or explicit assignment - see
    access.doctors_for_patient). Returns how many were sent; never
    raises (an email problem must not stop the alert itself)."""
    link = f"{settings.FRONTEND_URL}/doctor/alerts/{alert.id}"
    subject = f"[SALUS] {alert.severity.value.upper()}: {alert.title}"
    text = f"{alert.summary}\n\nOpen the alert: {link}\n\nSALUS supports decisions; the doctor decides."
    body = (
        f"<p><strong>{html.escape(alert.title)}</strong></p><p>{html.escape(alert.summary)}</p>"
        f'<p><a href="{html.escape(link)}">Open the alert in SALUS</a></p>'
        "<p style='color:#5b6577'>SALUS supports decisions; the doctor decides.</p>"
    )
    sent = 0
    for doctor in doctors_for_patient(db, patient):
        try:
            send_email(doctor.email, subject, body, text)
            sent += 1
        except Exception:  # pragma: no cover - depends on the mail server
            logger.exception("Could not email alert %s to %s", alert.id, doctor.email)
    return sent
