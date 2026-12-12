"""Administrator control panel: live overview (accounts, patients, alerts
raised / acknowledged / escalated, who is online), system health (data
arrival, database, risk model), runtime settings (alert threshold, quiet
period, demo generator speed) and the full audit log.

Belongs to: Module 10 Admin Panel.
"""

import time
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.errors import AppError
from app.modules.m01_data_intake.models.enums import GeneratorRunStatus
from app.modules.m01_data_intake.models.generator_run import GeneratorRun
from app.modules.m01_data_intake.models.observation import Observation
from app.modules.m02_sepsis_prediction.ml.sepsis_model import load_model
from app.modules.m02_sepsis_prediction.models.prediction import Prediction
from app.modules.m08_dashboard.models.alert import OPEN_ALERT_STATUSES, Alert
from app.modules.m08_dashboard.models.patient import Patient, PatientStatus
from app.modules.m08_dashboard.websocket.manager import manager
from app.modules.m09_auth_rbac.models.enums import UserRole, UserStatus
from app.modules.m09_auth_rbac.models.refresh_token import RefreshToken
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_role
from app.modules.m10_admin.models.audit_log import AuditLog
from app.modules.m10_admin.services import metrics
from app.modules.m10_admin.services.audit import log_action
from app.modules.m10_admin.services.settings_service import (
    EDITABLE_SETTINGS,
    get_setting,
    set_setting,
)

router = APIRouter(prefix="/admin", tags=["admin-system"])

_admin = require_role(UserRole.ADMIN)


class SettingOut(BaseModel):
    key: str
    label: str
    description: str
    type: str
    min: float
    max: float
    value: float
    default: float
    updated_at: datetime | None = None
    updated_by: str | None = None


class SettingUpdate(BaseModel):
    value: float


class AuditLogOut(BaseModel):
    id: uuid.UUID
    at: datetime
    action: str
    actor: str | None
    actor_type: str
    entity: str | None
    entity_id: str | None
    details: dict
    ip_address: str | None


class AuditLogPage(BaseModel):
    items: list[AuditLogOut]
    total: int
    page: int
    page_size: int


def _setting_out(db: Session, key: str) -> SettingOut:
    from app.modules.m10_admin.models.setting import Setting

    spec = EDITABLE_SETTINGS[key]
    row = db.query(Setting).filter(Setting.key == key).one_or_none()
    default = spec["default"]()
    updated_by = db.get(User, row.updated_by).full_name if row is not None and row.updated_by else None
    return SettingOut(
        key=key, label=spec["label"], description=spec["description"], type=spec["type"],
        min=spec["min"], max=spec["max"],
        value=float(get_setting(db, key, default)), default=float(default),
        updated_at=row.updated_at if row is not None else None, updated_by=updated_by,
    )


@router.get("/settings", response_model=list[SettingOut])
def list_settings(db: Session = Depends(get_db), _user: User = Depends(_admin)) -> list[SettingOut]:
    return [_setting_out(db, key) for key in EDITABLE_SETTINGS]


@router.put("/settings/{key}", response_model=SettingOut)
def update_setting(
    key: str, payload: SettingUpdate, db: Session = Depends(get_db), admin: User = Depends(_admin)
) -> SettingOut:
    spec = EDITABLE_SETTINGS.get(key)
    if spec is None:
        raise AppError("unknown_setting", "That setting cannot be changed here.", 404)
    value = payload.value
    if not spec["min"] <= value <= spec["max"]:
        message = f"Value must be between {spec['min']:g} and {spec['max']:g}."
        raise AppError("invalid_value", message, 422, fields={"value": message})
    if spec["type"] == "int":
        value = int(round(value))
    old = get_setting(db, key, spec["default"]())
    set_setting(db, key, value, admin.id, description=spec["description"])
    log_action(db, action="setting.updated", actor_user_id=admin.id, entity="setting", entity_id=key,
               details={"key": key, "old": old, "new": value})
    db.commit()
    return _setting_out(db, key)


@router.get("/overview")
def overview(
    hours: int = Query(24, ge=1, le=720), db: Session = Depends(get_db), _user: User = Depends(_admin)
) -> dict:
    now = datetime.now(UTC)
    since = now - timedelta(hours=hours)

    users_by_role = {
        role.value: count
        for role, count in db.query(User.role, func.count(User.id))
        .filter(User.status == UserStatus.ACTIVE)
        .group_by(User.role)
        .all()
    }
    waiting = db.query(func.count(User.id)).filter(
        User.role.in_([UserRole.DOCTOR, UserRole.NURSE]),
        User.status.in_([UserStatus.PENDING_APPROVAL, UserStatus.NEEDS_INFO]),
    ).scalar()
    signed_in = db.query(func.count(func.distinct(RefreshToken.user_id))).filter(
        RefreshToken.revoked_at.is_(None), RefreshToken.expires_at > now,
        RefreshToken.created_at >= now - timedelta(hours=12),
    ).scalar()

    alerts_raised = db.query(func.count(Alert.id)).filter(Alert.created_at >= since).scalar()
    alerts_ack = db.query(func.count(Alert.id)).filter(Alert.acknowledged_at >= since).scalar()
    alerts_esc = db.query(func.count(Alert.id)).filter(Alert.escalated_at >= since).scalar()
    alerts_res = db.query(func.count(Alert.id)).filter(Alert.resolved_at >= since).scalar()
    open_alerts = db.query(func.count(Alert.id)).filter(Alert.status.in_(OPEN_ALERT_STATUSES)).scalar()
    ack_seconds = db.query(
        func.avg(func.extract("epoch", Alert.acknowledged_at - Alert.created_at))
    ).filter(Alert.acknowledged_at >= since).scalar()

    admitted = db.query(func.count(Patient.id)).filter(Patient.status == PatientStatus.ADMITTED).scalar()
    readings = db.query(func.count(Observation.id)).filter(Observation.received_at >= since).scalar()
    scores = db.query(func.count(Prediction.id)).filter(Prediction.created_at >= since).scalar()
    last_reading = db.query(func.max(Observation.received_at)).scalar()
    generators = db.query(func.count(GeneratorRun.id)).filter(
        GeneratorRun.status == GeneratorRunStatus.RUNNING).scalar()

    t0 = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
        db_status, db_ms = "ok", round((time.perf_counter() - t0) * 1000, 2)
    except Exception:  # pragma: no cover - only when the database is down
        db_status, db_ms = "unreachable", None

    return {
        "generated_at": now,
        "period_hours": hours,
        "accounts": {"active_by_role": users_by_role, "awaiting_approval": waiting, "signed_in": signed_in,
                     "live_connections": manager.connection_count},
        "patients": {"admitted": admitted},
        "alerts": {"open": open_alerts, "raised": alerts_raised, "acknowledged": alerts_ack,
                   "escalated": alerts_esc, "resolved": alerts_res,
                   "avg_seconds_to_acknowledge": round(ack_seconds, 1) if ack_seconds is not None else None},
        "data": {"readings": readings, "risk_scores": scores, "last_reading_at": last_reading,
                 "generator_runs_running": generators},
        "health": {"database": db_status, "database_ms": db_ms, "model": load_model(), **metrics.snapshot()},
    }


@router.get("/audit-logs", response_model=AuditLogPage)
def audit_logs(
    action: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(_admin),
) -> AuditLogPage:
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action.ilike(f"{action.strip()}%"))
    total = query.count()
    rows = query.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    names = {
        u.id: u.full_name
        for u in db.query(User).filter(User.id.in_({r.actor_user_id for r in rows if r.actor_user_id})).all()
    }
    items = [
        AuditLogOut(
            id=r.id, at=r.created_at, action=r.action, actor=names.get(r.actor_user_id),
            actor_type=r.actor_type.value, entity=r.entity, entity_id=r.entity_id,
            details=r.details, ip_address=r.ip_address,
        )
        for r in rows
    ]
    return AuditLogPage(items=items, total=total, page=page, page_size=page_size)
