"""Linking a family member's account (Figma 16): invite by contact,
accept/decline, remove, and dependents (a child with no account of
their own). Never reveals whether an invited contact has a SALUS account
- the invite endpoint always returns the same response either way.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationStatus,
    MedicationWarning,
    WarningStatus,
)
from app.modules.m07_patient_portal.models.family_link import FamilyLink, FamilyLinkStatus
from app.modules.m07_patient_portal.models.notification import Notification, NotificationKind
from app.modules.m07_patient_portal.models.reminder import DoseStatus, ScheduledDose
from app.modules.m07_patient_portal.services.reminders import format_time_12h
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m08_dashboard.services.patients import add_dependent as create_dependent_patient
from app.modules.m08_dashboard.services.patients import get_or_create_portal_patient
from app.modules.m09_auth_rbac.models.enums import UserRole, UserStatus
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.schemas.validators import normalize_mobile_number
from app.modules.m09_auth_rbac.security import generate_opaque_token, hash_token
from app.modules.m09_auth_rbac.services.email import send_email
from app.modules.m10_admin.services.audit import log_action


def _find_user_by_contact(db: Session, contact: str) -> User | None:
    contact = contact.strip()
    if "@" in contact:
        return (
            db.query(User)
            .filter(User.email == contact.lower(), User.role == UserRole.PATIENT, User.status == UserStatus.ACTIVE)
            .one_or_none()
        )
    try:
        mobile = normalize_mobile_number(contact)
    except ValueError:
        return None
    return (
        db.query(User)
        .filter(User.mobile_number == mobile, User.role == UserRole.PATIENT, User.status == UserStatus.ACTIVE)
        .one_or_none()
    )


def invite_family_member(
    db: Session, *, owner: User, contact: str, relationship: str,
    can_view_medicines: bool, can_get_reminders: bool,
) -> None:
    """Always "succeeds" from the caller's point of view - the route
    returns the same generic message whether or not a match was found,
    so an attacker can't use this to discover which contacts have SALUS
    accounts. cannot_invite_self / already_linked are about the OWNER's
    own request, not about the target, so those are safe to surface."""
    target_user = _find_user_by_contact(db, contact)
    if target_user is None:
        return
    if target_user.id == owner.id:
        raise AppError("cannot_invite_self", "You cannot invite yourself.", 422)

    patient = get_or_create_portal_patient(db, target_user)
    existing = (
        db.query(FamilyLink)
        .filter(
            FamilyLink.owner_user_id == owner.id, FamilyLink.patient_id == patient.id,
            FamilyLink.status.in_([FamilyLinkStatus.INVITED, FamilyLinkStatus.ACTIVE]),
        )
        .one_or_none()
    )
    if existing is not None:
        raise AppError("already_linked", "You already have an invite or active link with this person.", 409)

    token = generate_opaque_token()
    now = datetime.now(UTC)
    link = FamilyLink(
        owner_user_id=owner.id, patient_id=patient.id, relationship_=relationship,
        can_view_medicines=can_view_medicines, can_get_reminders=can_get_reminders,
        status=FamilyLinkStatus.INVITED, invited_contact=contact, invite_token_hash=hash_token(token),
        invited_at=now,
    )
    db.add(link)
    db.flush()

    db.add(
        Notification(
            user_id=target_user.id, kind=NotificationKind.FAMILY_INVITE, title="Family invite",
            body=f"{owner.full_name} wants to help look after your medicines.",
            data={"link_id": str(link.id), "token": token},
        )
    )
    log_action(
        db, action="family.invite_sent", actor_user_id=owner.id, entity="family_link",
        entity_id=link.id, details={"relationship": relationship},
    )
    db.commit()

    accept_url = f"{settings.FRONTEND_URL}/family/invites/{token}/accept"
    send_email(
        target_user.email, "You've been invited to a SALUS family link",
        f"<p>{owner.full_name} wants to help look after your medicines on SALUS.</p>"
        f'<p><a href="{accept_url}">Accept or decline this invite</a></p>',
    )


def _get_invite_by_token(db: Session, token: str) -> FamilyLink:
    token_hash = hash_token(token)
    link = (
        db.query(FamilyLink)
        .filter(FamilyLink.invite_token_hash == token_hash, FamilyLink.status == FamilyLinkStatus.INVITED)
        .one_or_none()
    )
    if link is None:
        raise AppError("invalid_or_expired", "This invite is invalid or has expired.", 400)
    if link.invited_at is not None:
        expires_at = link.invited_at + timedelta(days=settings.FAMILY_INVITE_EXPIRE_DAYS)
        if datetime.now(UTC) > expires_at:
            raise AppError("invalid_or_expired", "This invite is invalid or has expired.", 400)
    return link


def accept_invite(db: Session, *, token: str, current_user: User) -> FamilyLink:
    link = _get_invite_by_token(db, token)
    patient = get_or_create_portal_patient(db, current_user)
    if link.patient_id != patient.id:
        raise AppError("forbidden", "This invite is not for your account.", 403)

    link.status = FamilyLinkStatus.ACTIVE
    link.accepted_at = datetime.now(UTC)
    log_action(
        db, action="family.invite_accepted", actor_user_id=current_user.id, entity="family_link",
        entity_id=link.id,
    )
    db.commit()
    return link


def decline_invite(db: Session, *, token: str, current_user: User) -> FamilyLink:
    link = _get_invite_by_token(db, token)
    patient = get_or_create_portal_patient(db, current_user)
    if link.patient_id != patient.id:
        raise AppError("forbidden", "This invite is not for your account.", 403)

    link.status = FamilyLinkStatus.DECLINED
    log_action(
        db, action="family.invite_declined", actor_user_id=current_user.id, entity="family_link",
        entity_id=link.id,
    )
    db.commit()
    return link


def remove_link(db: Session, *, link: FamilyLink, current_user: User) -> FamilyLink:
    patient = db.get(Patient, link.patient_id)
    if current_user.id not in (link.owner_user_id, patient.user_id if patient else None):
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)

    link.status = FamilyLinkStatus.REMOVED
    link.removed_at = datetime.now(UTC)
    link.removed_by = current_user.id
    log_action(
        db, action="family.link_removed", actor_user_id=current_user.id, entity="family_link",
        entity_id=link.id,
    )
    db.commit()
    return link


def add_dependent(
    db: Session, *, owner: User, full_name: str, date_of_birth, sex: str, relationship: str,
) -> dict:
    """Returns a dict shaped like CaredForPersonOut - a freshly added
    dependent has no doses/warnings yet, so this is cheaper than calling
    family_home() just to describe the one new entry."""
    patient = create_dependent_patient(db, full_name=full_name, date_of_birth=date_of_birth, sex=sex)
    link = FamilyLink(
        owner_user_id=owner.id, patient_id=patient.id, relationship_=relationship,
        can_view_medicines=True, can_get_reminders=True, status=FamilyLinkStatus.ACTIVE,
        accepted_at=datetime.now(UTC),
    )
    db.add(link)
    db.flush()
    log_action(
        db, action="family.dependent_added", actor_user_id=owner.id, entity="patient",
        entity_id=patient.id, details={"full_name": full_name, "relationship": relationship},
    )
    db.commit()
    return {
        "patient_id": patient.id, "link_id": link.id, "full_name": patient.full_name,
        "relationship": link.relationship_.value, "age_years": age_years(patient.date_of_birth),
        "next_dose_text": None, "open_warnings_count": 0, "is_dependent": True, "medicines_total": 0,
    }


def _medicines_total(db: Session, patient_id) -> int:
    return (
        db.query(Medication)
        .filter(Medication.patient_id == patient_id, Medication.status == MedicationStatus.ACTIVE)
        .count()
    )


def _next_dose_text(db: Session, patient: Patient, now: datetime) -> str | None:
    from app.modules.m04_riskbridge.models.medication import Medication

    dose = (
        db.query(ScheduledDose)
        .filter(ScheduledDose.patient_id == patient.id, ScheduledDose.status == DoseStatus.DUE, ScheduledDose.due_at >= now)
        .order_by(ScheduledDose.due_at)
        .first()
    )
    if dose is None:
        return None
    medication = db.get(Medication, dose.medication_id)
    if medication is None:
        return None
    return f"{medication.brand_name} {medication.strength or ''} at {format_time_12h(dose.due_at)}".replace("  ", " ").strip()


def age_years(date_of_birth) -> int:
    today = datetime.now(UTC).date()
    years = today.year - date_of_birth.year
    if (today.month, today.day) < (date_of_birth.month, date_of_birth.day):
        years -= 1
    return years


def family_home(db: Session, owner: User, now: datetime) -> dict:
    cared_for = []
    links = (
        db.query(FamilyLink)
        .filter(FamilyLink.owner_user_id == owner.id, FamilyLink.status == FamilyLinkStatus.ACTIVE)
        .all()
    )
    for link in links:
        patient = db.get(Patient, link.patient_id)
        if patient is None:
            continue
        open_warnings = (
            db.query(MedicationWarning)
            .filter(MedicationWarning.patient_id == patient.id, MedicationWarning.status == WarningStatus.OPEN)
            .count()
        )
        cared_for.append(
            {
                "patient_id": patient.id, "link_id": link.id, "full_name": patient.full_name,
                "relationship": link.relationship_.value, "age_years": age_years(patient.date_of_birth),
                "next_dose_text": _next_dose_text(db, patient, now),
                "open_warnings_count": open_warnings, "is_dependent": patient.user_id is None,
                "medicines_total": _medicines_total(db, patient.id),
            }
        )

    invites_sent = [
        {
            "link_id": link.id, "contact": link.invited_contact, "relationship": link.relationship_.value,
            "invited_at": link.invited_at,
        }
        for link in db.query(FamilyLink)
        .filter(FamilyLink.owner_user_id == owner.id, FamilyLink.status == FamilyLinkStatus.INVITED)
        .all()
    ]

    invites_received = []
    my_patient = db.query(Patient).filter(Patient.user_id == owner.id).one_or_none()
    if my_patient is not None:
        received = (
            db.query(FamilyLink)
            .filter(FamilyLink.patient_id == my_patient.id, FamilyLink.status == FamilyLinkStatus.INVITED)
            .all()
        )
        for link in received:
            from_user = db.get(User, link.owner_user_id)
            invites_received.append(
                {
                    "link_id": link.id, "from_name": from_user.full_name if from_user else "Unknown",
                    "relationship": link.relationship_.value, "invited_at": link.invited_at,
                }
            )

    return {"cared_for": cared_for, "invites_sent": invites_sent, "invites_received": invites_received}


def get_link_or_404(db: Session, link_id: uuid.UUID) -> FamilyLink:
    link = db.get(FamilyLink, link_id)
    if link is None:
        raise AppError("not_found", "Family link not found.", 404)
    return link
