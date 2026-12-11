"""Link a family member's account (Figma 16).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.m07_patient_portal.schemas.family_link import (
    CaredForPersonOut,
    DependentCreate,
    FamilyHomeOut,
    FamilyInviteCreate,
    PendingInviteOut,
    ReceivedInviteOut,
)
from app.modules.m07_patient_portal.services import family as family_service
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_role

router = APIRouter(prefix="/portal/family", tags=["portal-family"])

_GENERIC_INVITE_MESSAGE = "If that contact has a SALUS account, an invite has been sent."


@router.get("", response_model=FamilyHomeOut)
def get_family_home(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> FamilyHomeOut:
    data = family_service.family_home(db, current_user, datetime.now(UTC))
    return FamilyHomeOut(
        cared_for=[CaredForPersonOut(**row) for row in data["cared_for"]],
        invites_sent=[PendingInviteOut(**row) for row in data["invites_sent"]],
        invites_received=[ReceivedInviteOut(**row) for row in data["invites_received"]],
    )


@router.post("/invites")
def send_invite(
    payload: FamilyInviteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> dict:
    family_service.invite_family_member(
        db, owner=current_user, contact=payload.contact, relationship=payload.relationship,
        can_view_medicines=payload.can_view_medicines, can_get_reminders=payload.can_get_reminders,
    )
    return {"message": _GENERIC_INVITE_MESSAGE}


@router.post("/invites/{token}/accept")
def accept_invite(
    token: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> dict:
    family_service.accept_invite(db, token=token, current_user=current_user)
    return {"message": "Invite accepted."}


@router.post("/invites/{token}/decline")
def decline_invite(
    token: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> dict:
    family_service.decline_invite(db, token=token, current_user=current_user)
    return {"message": "Invite declined."}


@router.post("/dependents", response_model=CaredForPersonOut, status_code=201)
def add_dependent(
    payload: DependentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> CaredForPersonOut:
    row = family_service.add_dependent(
        db, owner=current_user, full_name=payload.full_name, date_of_birth=payload.date_of_birth,
        sex=payload.sex, relationship=payload.relationship,
    )
    return CaredForPersonOut(**row)


@router.delete("/links/{link_id}")
def remove_link(
    link_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> dict:
    link = family_service.get_link_or_404(db, link_id)
    family_service.remove_link(db, link=link, current_user=current_user)
    return {"message": "Family link removed."}
