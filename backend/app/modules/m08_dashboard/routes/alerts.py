"""List alerts, view an alert with its reasoning trace, and act on it:
nurses and doctors acknowledge, nurses escalate to the doctor, and only
doctors resolve (record what was done).

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.errors import AppError
from app.modules.m08_dashboard.models.alert import OPEN_ALERT_STATUSES, Alert, AlertStatus
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m08_dashboard.schemas.alert import (
    AlertDetail,
    AlertOut,
    EscalateRequest,
    ResolveRequest,
    alert_to_out,
)
from app.modules.m08_dashboard.services.access import get_visible_patient, visible_patients_query
from app.modules.m08_dashboard.websocket.events import alert_status_event, publish_for_patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_permission, require_role
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(prefix="/alerts", tags=["alerts"])

_staff = require_role(UserRole.DOCTOR, UserRole.NURSE)


def _load(db: Session, user: User, alert_id: uuid.UUID) -> Alert:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise AppError("not_found", "Alert not found.", 404)
    get_visible_patient(db, user, alert.patient_id)  # 404 if not theirs
    return alert


@router.get("", response_model=list[AlertOut])
def list_alerts(
    status: str = Query("open", pattern="^(open|resolved|all)$"),
    patient_id: uuid.UUID | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(_staff),
) -> list[AlertOut]:
    visible = visible_patients_query(db, user).with_entities(Patient.id)
    query = db.query(Alert).filter(Alert.patient_id.in_(visible))
    if patient_id is not None:
        query = query.filter(Alert.patient_id == patient_id)
    if status == "open":
        query = query.filter(Alert.status.in_(OPEN_ALERT_STATUSES))
    elif status == "resolved":
        query = query.filter(Alert.status == AlertStatus.RESOLVED)
    alerts = query.order_by(Alert.last_seen_at.desc()).limit(limit).all()
    users: dict = {}
    return [alert_to_out(a, users=users) for a in alerts]


@router.get("/{alert_id}", response_model=AlertDetail)
def get_alert(alert_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(_staff)) -> AlertDetail:
    return alert_to_out(_load(db, user, alert_id), detail=True)


def _finish(db: Session, alert: Alert, user: User, action: str) -> AlertDetail:
    log_action(db, action=action, actor_user_id=user.id, entity="alert", entity_id=alert.id,
               details={"patient_mrn": alert.patient.mrn})
    db.commit()
    db.refresh(alert)
    publish_for_patient(alert.patient, alert_status_event(alert))
    return alert_to_out(alert, detail=True)


@router.post("/{alert_id}/acknowledge", response_model=AlertDetail)
def acknowledge(alert_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(_staff)) -> AlertDetail:
    alert = _load(db, user, alert_id)
    if alert.status != AlertStatus.NEW:
        raise AppError("invalid_state", "Only a new alert can be acknowledged.", 409)
    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_by = user.id
    alert.acknowledged_at = datetime.now(UTC)
    return _finish(db, alert, user, "alert.acknowledged")


@router.post("/{alert_id}/escalate", response_model=AlertDetail)
def escalate(
    alert_id: uuid.UUID,
    payload: EscalateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("escalate_alerts")),
) -> AlertDetail:
    alert = _load(db, user, alert_id)
    if alert.status not in (AlertStatus.NEW, AlertStatus.ACKNOWLEDGED):
        raise AppError("invalid_state", "This alert has already been escalated or resolved.", 409)
    now = datetime.now(UTC)
    if alert.acknowledged_at is None:
        alert.acknowledged_by, alert.acknowledged_at = user.id, now
    alert.status = AlertStatus.ESCALATED
    alert.escalated_by = user.id
    alert.escalated_at = now
    alert.escalation_note = payload.note.strip() or None
    return _finish(db, alert, user, "alert.escalated")


@router.post("/{alert_id}/resolve", response_model=AlertDetail)
def resolve(
    alert_id: uuid.UUID,
    payload: ResolveRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("act_on_alerts")),
) -> AlertDetail:
    alert = _load(db, user, alert_id)
    if alert.status == AlertStatus.RESOLVED:
        raise AppError("invalid_state", "This alert is already resolved.", 409)
    now = datetime.now(UTC)
    if alert.acknowledged_at is None:
        alert.acknowledged_by, alert.acknowledged_at = user.id, now
    alert.status = AlertStatus.RESOLVED
    alert.resolved_by = user.id
    alert.resolved_at = now
    alert.resolution_note = payload.note
    return _finish(db, alert, user, "alert.resolved")
