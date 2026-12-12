"""Emails the doctors of a ward when a new sepsis alert is raised for one of
their patients, so an alert is noticed even when nobody has the dashboard
open. Uses the Module 9 email service: with no SMTP server configured
(development), the message is written to the server log instead.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import html
import logging

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.m09_auth_rbac.models.enums import UserRole, UserStatus
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.services.email import send_email

logger = logging.getLogger(__name__)


def ward_doctors(db: Session, ward_id) -> list[User]:
    return (
        db.query(User)
        .join(StaffProfile, StaffProfile.user_id == User.id)
        .filter(User.role == UserRole.DOCTOR, User.status == UserStatus.ACTIVE, StaffProfile.ward_id == ward_id)
        .all()
    )


def notify_alert_raised(db: Session, patient, alert) -> int:
    """Send the alert email to every active doctor in the patient's ward.
    Returns how many were sent; never raises (an email problem must not
    stop the alert itself)."""
    link = f"{settings.FRONTEND_URL}/doctor/alerts/{alert.id}"
    subject = f"[SALUS] {alert.severity.value.upper()}: {alert.title}"
    text = f"{alert.summary}\n\nOpen the alert: {link}\n\nSALUS supports decisions; the doctor decides."
    body = (
        f"<p><strong>{html.escape(alert.title)}</strong></p><p>{html.escape(alert.summary)}</p>"
        f'<p><a href="{html.escape(link)}">Open the alert in SALUS</a></p>'
        "<p style='color:#5b6577'>SALUS supports decisions; the doctor decides.</p>"
    )
    sent = 0
    for doctor in ward_doctors(db, patient.ward_id):
        try:
            send_email(doctor.email, subject, body, text)
            sent += 1
        except Exception:  # pragma: no cover - depends on the mail server
            logger.exception("Could not email alert %s to %s", alert.id, doctor.email)
    return sent
