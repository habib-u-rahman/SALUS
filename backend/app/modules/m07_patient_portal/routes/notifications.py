"""In-app notifications - the frontend polls/reads these.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m07_patient_portal.models.notification import Notification
from app.modules.m07_patient_portal.schemas.notification import NotificationOut
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_role

router = APIRouter(prefix="/portal/notifications", tags=["portal-notifications"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread: bool | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> list[NotificationOut]:
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread:
        query = query.filter(Notification.read_at.is_(None))
    rows = query.order_by(Notification.created_at.desc()).limit(200).all()
    return [NotificationOut.model_validate(n) for n in rows]


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> NotificationOut:
    notification = db.get(Notification, notification_id)
    if notification is None or notification.user_id != current_user.id:
        raise AppError("not_found", "Notification not found.", 404)
    if notification.read_at is None:
        notification.read_at = datetime.now(UTC)
        db.commit()
        db.refresh(notification)
    return NotificationOut.model_validate(notification)


@router.post("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> dict:
    count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.read_at.is_(None))
        .update({"read_at": datetime.now(UTC)}, synchronize_session=False)
    )
    db.commit()
    return {"marked_read": count}
