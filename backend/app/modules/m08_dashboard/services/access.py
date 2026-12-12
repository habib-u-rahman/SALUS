"""Which patients a user may see, for lists, alerts and the live
WebSocket feed. The rule matches m09_auth_rbac.permissions
.require_patient_access (which guards every single-patient route) and
extends it with explicit assignments:

- doctor / nurse: admitted patients in their own ward, patients they are
  the attending doctor of, and patients assigned to them (a nurse covering
  another ward, for instance)
- patient: only their own record
- admin: no clinical records

assigned_patient_ids() is what a nurse's "My patients" list uses.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.m08_dashboard.models.assignment import Assignment
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.enums import UserRole, UserStatus
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User


def _assigned_subquery(user_id: uuid.UUID):
    return select(Assignment.patient_id).where(
        Assignment.user_id == user_id, Assignment.unassigned_at.is_(None)
    )


def _assigned_doctors_subquery(patient_id: uuid.UUID):
    return select(Assignment.user_id).where(
        Assignment.patient_id == patient_id,
        Assignment.role_in_case == "doctor",
        Assignment.unassigned_at.is_(None),
    )


def visible_patients_query(db: Session, user: User):
    query = db.query(Patient)
    if user.role in (UserRole.DOCTOR, UserRole.NURSE):
        ward_id = user.staff_profile.ward_id if user.staff_profile else None
        return query.filter(
            or_(
                Patient.ward_id == ward_id,
                Patient.attending_doctor_id == user.id,
                Patient.id.in_(_assigned_subquery(user.id)),
            )
        )
    if user.role == UserRole.PATIENT:
        return query.filter(Patient.user_id == user.id)
    return query.filter(Patient.id.is_(None))  # admin: none


def visible_patient_ids(db: Session, user: User) -> set[uuid.UUID]:
    return {pid for (pid,) in visible_patients_query(db, user).with_entities(Patient.id).all()}


def assigned_patient_ids(db: Session, user: User) -> set[uuid.UUID]:
    return {pid for (pid,) in db.execute(_assigned_subquery(user.id)).all()}


def doctors_for_patient(db: Session, patient: Patient) -> list[User]:
    """Every active doctor who may see this patient - mirrors
    visible_patients_query's rule (ward, attending, or explicit
    assignment) so live WebSocket events and alert emails reach the same
    doctors the REST API already lets see this patient."""
    return (
        db.query(User)
        .outerjoin(StaffProfile, StaffProfile.user_id == User.id)
        .filter(User.role == UserRole.DOCTOR, User.status == UserStatus.ACTIVE)
        .filter(
            or_(
                StaffProfile.ward_id == patient.ward_id,
                User.id == patient.attending_doctor_id,
                User.id.in_(_assigned_doctors_subquery(patient.id)),
            )
        )
        .distinct()
        .all()
    )


def get_visible_patient(db: Session, user: User, patient_id: uuid.UUID) -> Patient:
    """Load a patient the user may see; 404 otherwise."""
    patient = visible_patients_query(db, user).filter(Patient.id == patient_id).one_or_none()
    if patient is None:
        raise AppError("not_found", "Patient not found.", 404)
    return patient
