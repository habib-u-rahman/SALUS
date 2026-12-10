"""Profile and personal settings endpoints.

Belongs to: Module 9 Login & Role-Based Access.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m08_dashboard.models.ward import Ward
from app.modules.m09_auth_rbac.models.refresh_token import RefreshToken
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.schemas.user import (
    ChangePasswordRequest,
    UserMeResponse,
    UserUpdateRequest,
)
from app.modules.m09_auth_rbac.security import hash_password, verify_password
from app.modules.m09_auth_rbac.services.email import send_password_changed_email

router = APIRouter(prefix="/users", tags=["users"])


def _user_me_response(db: Session, user: User) -> UserMeResponse:
    ward_name = None
    if user.staff_profile is not None:
        ward = db.get(Ward, user.staff_profile.ward_id)
        ward_name = ward.name if ward else None
    return UserMeResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        mobile_number=user.mobile_number,
        role=user.role.value,
        status=user.status.value,
        email_verified_at=user.email_verified_at,
        ward=ward_name,
    )


@router.get("/me", response_model=UserMeResponse)
def get_me(
    current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)
) -> UserMeResponse:
    return _user_me_response(db, current_user)


@router.patch("/me", response_model=UserMeResponse)
def update_me(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> UserMeResponse:
    if payload.mobile_number and payload.mobile_number != current_user.mobile_number:
        taken = (
            db.query(User)
            .filter(User.mobile_number == payload.mobile_number, User.id != current_user.id)
            .first()
        )
        if taken is not None:
            raise AppError(
                "mobile_taken",
                "An account with this mobile number already exists.",
                409,
                fields={"mobile_number": "Already registered."},
            )
        current_user.mobile_number = payload.mobile_number

    if payload.full_name:
        current_user.full_name = payload.full_name

    db.commit()
    return _user_me_response(db, current_user)


@router.post("/me/change-password", response_model=UserMeResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> UserMeResponse:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise AppError(
            "invalid_credentials",
            "Your current password is incorrect.",
            401,
            fields={"current_password": "Incorrect password."},
        )

    now = datetime.now(UTC)
    current_user.password_hash = hash_password(payload.new_password)
    current_user.password_changed_at = now

    db.query(RefreshToken).filter(
        RefreshToken.user_id == current_user.id, RefreshToken.revoked_at.is_(None)
    ).update({"revoked_at": now})

    db.commit()
    send_password_changed_email(current_user.email, current_user.full_name)
    return _user_me_response(db, current_user)
