"""Manage users/roles more broadly than the one-time "Account requests"
approval flow: list all users, change role/ward, activate/suspend.

Belongs to: Module 10 Admin Panel.
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m08_dashboard.models.ward import Ward
from app.modules.m09_auth_rbac.models.enums import UserRole, UserStatus
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_role
from app.modules.m10_admin.schemas.admin_user import AdminUserListItem, AdminUserUpdateRequest
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(prefix="/admin", tags=["admin"])


def _to_item(db: Session, user: User) -> AdminUserListItem:
    ward_name = None
    if user.staff_profile is not None:
        ward = db.get(Ward, user.staff_profile.ward_id)
        ward_name = ward.name if ward else None
    return AdminUserListItem(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role.value,
        status=user.status.value,
        ward=ward_name,
    )


@router.get("/users", response_model=list[AdminUserListItem])
def list_users(
    role: str | None = None,
    status: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.ADMIN)),
) -> list[AdminUserListItem]:
    query = db.query(User)
    if role:
        try:
            query = query.filter(User.role == UserRole(role))
        except ValueError as exc:
            raise AppError("invalid_role", "Invalid role filter.", 422) from exc
    if status:
        try:
            query = query.filter(User.status == UserStatus(status))
        except ValueError as exc:
            raise AppError("invalid_status", "Invalid status filter.", 422) from exc
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(User.full_name.ilike(like), User.email.ilike(like)))

    users = query.order_by(User.created_at.desc()).all()
    return [_to_item(db, u) for u in users]


@router.patch("/users/{user_id}", response_model=AdminUserListItem)
def update_user(
    user_id: uuid.UUID,
    payload: AdminUserUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(UserRole.ADMIN)),
) -> AdminUserListItem:
    user = db.get(User, user_id)
    if user is None:
        raise AppError("not_found", "User not found.", 404)

    is_self = user.id == admin.id
    demotes_self = is_self and payload.role is not None and payload.role != UserRole.ADMIN.value
    suspends_self = is_self and payload.status is not None and payload.status != UserStatus.ACTIVE.value
    if demotes_self or suspends_self:
        raise AppError(
            "cannot_modify_self", "You cannot suspend or demote your own account.", 400
        )

    if payload.role:
        try:
            user.role = UserRole(payload.role)
        except ValueError as exc:
            raise AppError("invalid_role", "Invalid role.", 422) from exc

    if payload.status:
        try:
            user.status = UserStatus(payload.status)
        except ValueError as exc:
            raise AppError("invalid_status", "Invalid status.", 422) from exc

    if payload.ward_id:
        ward = db.get(Ward, payload.ward_id)
        if ward is None or not ward.is_active:
            raise AppError("invalid_ward", "Select a valid ward.", 422)
        if user.staff_profile is not None:
            user.staff_profile.ward_id = payload.ward_id

    log_action(
        db, action="admin.user_updated", actor_user_id=admin.id, entity="user", entity_id=user.id
    )
    db.commit()
    return _to_item(db, user)


@router.delete("/users/{user_id}", status_code=204)
def delete_user(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(UserRole.ADMIN)),
) -> None:
    user = db.get(User, user_id)
    if user is None:
        raise AppError("not_found", "User not found.", 404)

    if user.id == admin.id:
        raise AppError("cannot_delete_self", "You cannot delete your own account.", 400)

    log_action(
        db,
        action="admin.user_deleted",
        actor_user_id=admin.id,
        entity="user",
        entity_id=user.id,
        details={"full_name": user.full_name, "email": user.email, "role": user.role.value},
    )
    db.delete(user)
    db.commit()
