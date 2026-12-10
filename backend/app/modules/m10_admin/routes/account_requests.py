"""List pending doctor/nurse account requests and approve/reject/request
more info - Figma screens 32 (list) and 33 (review).

Belongs to: Module 10 Admin Panel.
"""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m08_dashboard.models.ward import Ward
from app.modules.m09_auth_rbac.models.enums import LicenceType, UserRole, UserStatus
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import permissions_for_role, require_role
from app.modules.m09_auth_rbac.services.account_checks import (
    checks_label,
    checks_passed_total,
    compute_checks,
)
from app.modules.m09_auth_rbac.services.email import (
    send_approved_email,
    send_needs_info_email,
    send_rejected_email,
)
from app.modules.m10_admin.schemas.account_request import (
    AccountRequestCounts,
    AccountRequestDetail,
    AccountRequestListItem,
    AccountRequestListResponse,
    AccountRequestUpdateRequest,
    ApproveRequest,
    CheckResult,
    RecentDecisionItem,
    RejectRequest,
    RequestInfoRequest,
)
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(prefix="/admin/account-requests", tags=["admin-account-requests"])

_STATUS_BUCKETS: dict[str, list[UserStatus]] = {
    "waiting": [UserStatus.PENDING_APPROVAL, UserStatus.NEEDS_INFO],
    "approved": [UserStatus.ACTIVE],
    "rejected": [UserStatus.REJECTED],
}


def _status_bucket(status_param: str) -> list[UserStatus]:
    bucket = _STATUS_BUCKETS.get(status_param)
    if bucket is None:
        raise AppError(
            "invalid_status", "status must be one of waiting, approved, rejected.", 422
        )
    return bucket


def _base_staff_query(db: Session):
    return (
        db.query(User, StaffProfile)
        .join(StaffProfile, StaffProfile.user_id == User.id)
        .filter(User.role.in_([UserRole.DOCTOR, UserRole.NURSE]))
    )


def _licence_label(sp: StaffProfile) -> str:
    prefix = "PMDC" if sp.licence_type == LicenceType.PMDC else "Staff ID"
    return f"{prefix} {sp.licence_number}"


def _get_request_or_404(db: Session, user_id: uuid.UUID) -> tuple[User, StaffProfile]:
    user = db.get(User, user_id)
    if user is None or user.role not in (UserRole.DOCTOR, UserRole.NURSE) or user.staff_profile is None:
        raise AppError("not_found", "Account request not found.", 404)
    return user, user.staff_profile


def _to_detail(db: Session, user: User, sp: StaffProfile) -> AccountRequestDetail:
    ward = db.get(Ward, sp.ward_id)
    checks = sp.checks or {}
    passed, total = checks_passed_total(checks) if checks else (0, 4)
    return AccountRequestDetail(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        mobile_number=user.mobile_number,
        role=user.role.value,
        ward=ward.name if ward else None,
        ward_id=sp.ward_id,
        licence_type=sp.licence_type.value,
        licence_number=sp.licence_number,
        status=user.status.value,
        signed_up_at=user.created_at,
        permissions=permissions_for_role(user.role),
        checks={k: CheckResult(**v) for k, v in checks.items()},
        checks_passed=passed,
        checks_total=total,
        review_note=sp.review_note,
        rejection_reason=sp.rejection_reason,
        info_request_message=sp.info_request_message,
    )


@router.get("", response_model=AccountRequestListResponse)
def list_account_requests(
    status: str = "waiting",
    q: str | None = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.ADMIN)),
) -> AccountRequestListResponse:
    base = _base_staff_query(db)

    counts = AccountRequestCounts(
        waiting=base.filter(User.status.in_(_status_bucket("waiting"))).count(),
        approved=base.filter(User.status.in_(_status_bucket("approved"))).count(),
        rejected=base.filter(User.status.in_(_status_bucket("rejected"))).count(),
    )

    query = base.filter(User.status.in_(_status_bucket(status)))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                User.full_name.ilike(like),
                User.email.ilike(like),
                StaffProfile.licence_number.ilike(like),
            )
        )

    total = query.count()
    rows = (
        query.order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        AccountRequestListItem(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role.value,
            ward=db.get(Ward, sp.ward_id).name if sp.ward_id else None,
            licence=_licence_label(sp),
            signed_up_at=user.created_at,
            checks_passed=checks_passed_total(sp.checks)[0] if sp.checks else 0,
            checks_total=checks_passed_total(sp.checks)[1] if sp.checks else 4,
            checks_label=checks_label(sp.checks) if sp.checks else "Pending email verification",
            status=user.status.value,
        )
        for user, sp in rows
    ]

    return AccountRequestListResponse(items=items, counts=counts, total=total, page=page, page_size=page_size)


@router.get("/recent-decisions", response_model=list[RecentDecisionItem])
def recent_decisions(
    hours: int = 24,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.ADMIN)),
) -> list[RecentDecisionItem]:
    since = datetime.now(UTC) - timedelta(hours=hours)
    rows = (
        db.query(User, StaffProfile)
        .join(StaffProfile, StaffProfile.user_id == User.id)
        .filter(
            StaffProfile.reviewed_at.isnot(None),
            StaffProfile.reviewed_at >= since,
            User.status.in_([UserStatus.ACTIVE, UserStatus.REJECTED]),
        )
        .order_by(StaffProfile.reviewed_at.desc())
        .all()
    )
    reviewer_ids = {sp.reviewed_by for _, sp in rows if sp.reviewed_by}
    reviewers = (
        {u.id: u for u in db.query(User).filter(User.id.in_(reviewer_ids)).all()}
        if reviewer_ids
        else {}
    )
    return [
        RecentDecisionItem(
            id=user.id,
            full_name=user.full_name,
            role=user.role.value,
            decision="approved" if user.status == UserStatus.ACTIVE else "rejected",
            decided_at=sp.reviewed_at,
            decided_by=reviewers[sp.reviewed_by].full_name if sp.reviewed_by in reviewers else None,
        )
        for user, sp in rows
    ]


@router.get("/{user_id}", response_model=AccountRequestDetail)
def get_account_request(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(UserRole.ADMIN)),
) -> AccountRequestDetail:
    user, sp = _get_request_or_404(db, user_id)
    return _to_detail(db, user, sp)


@router.patch("/{user_id}", response_model=AccountRequestDetail)
def update_account_request(
    user_id: uuid.UUID,
    payload: AccountRequestUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(UserRole.ADMIN)),
) -> AccountRequestDetail:
    user, sp = _get_request_or_404(db, user_id)

    if payload.email and payload.email != user.email:
        if db.query(User).filter(User.email == payload.email, User.id != user.id).first():
            raise AppError("email_taken", "Email already in use.", 409, fields={"email": "Already in use."})
        user.email = payload.email

    if payload.full_name:
        user.full_name = payload.full_name

    if payload.mobile_number and payload.mobile_number != user.mobile_number:
        if (
            db.query(User)
            .filter(User.mobile_number == payload.mobile_number, User.id != user.id)
            .first()
        ):
            raise AppError(
                "mobile_taken", "Mobile number already in use.", 409,
                fields={"mobile_number": "Already in use."},
            )
        user.mobile_number = payload.mobile_number

    if payload.licence_number and payload.licence_number != sp.licence_number:
        cleaned = payload.licence_number.strip().upper()
        if (
            db.query(StaffProfile)
            .filter(StaffProfile.licence_number == cleaned, StaffProfile.user_id != user.id)
            .first()
        ):
            raise AppError(
                "licence_taken", "Licence/staff ID already in use.", 409,
                fields={"licence_number": "Already in use."},
            )
        sp.licence_number = cleaned

    if payload.role:
        try:
            user.role = UserRole(payload.role)
        except ValueError as exc:
            raise AppError(
                "invalid_role", "Role must be doctor, nurse, or admin.", 422,
                fields={"role": "Invalid role."},
            ) from exc

    if payload.ward_id:
        ward = db.get(Ward, payload.ward_id)
        if ward is None or not ward.is_active:
            raise AppError("invalid_ward", "Select a valid ward.", 422, fields={"ward_id": "Not found or inactive."})
        sp.ward_id = payload.ward_id

    sp.checks = compute_checks(
        db,
        email=user.email,
        licence_type=sp.licence_type,
        licence_number=sp.licence_number,
        email_verified_at=user.email_verified_at,
        exclude_user_id=user.id,
    )

    log_action(
        db, action="admin.account_request_updated", actor_user_id=admin.id,
        entity="user", entity_id=user.id,
    )
    db.commit()
    return _to_detail(db, user, sp)


@router.post("/{user_id}/approve", response_model=AccountRequestDetail)
def approve_account_request(
    user_id: uuid.UUID,
    payload: ApproveRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(UserRole.ADMIN)),
) -> AccountRequestDetail:
    user, sp = _get_request_or_404(db, user_id)

    if payload.role:
        try:
            user.role = UserRole(payload.role)
        except ValueError as exc:
            raise AppError("invalid_role", "Role must be doctor, nurse, or admin.", 422) from exc
    if payload.ward_id:
        ward = db.get(Ward, payload.ward_id)
        if ward is None or not ward.is_active:
            raise AppError("invalid_ward", "Select a valid ward.", 422)
        sp.ward_id = payload.ward_id

    now = datetime.now(UTC)
    user.status = UserStatus.ACTIVE
    sp.reviewed_by = admin.id
    sp.reviewed_at = now
    sp.review_note = payload.note
    sp.rejection_reason = None
    sp.info_request_message = None

    log_action(
        db, action="admin.account_approved", actor_user_id=admin.id, entity="user",
        entity_id=user.id, details={"role": user.role.value, "note": payload.note},
    )
    db.commit()

    ward = db.get(Ward, sp.ward_id)
    send_approved_email(user.email, user.full_name, user.role.value, ward.name if ward else None)
    return _to_detail(db, user, sp)


@router.post("/{user_id}/reject", response_model=AccountRequestDetail)
def reject_account_request(
    user_id: uuid.UUID,
    payload: RejectRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(UserRole.ADMIN)),
) -> AccountRequestDetail:
    user, sp = _get_request_or_404(db, user_id)

    now = datetime.now(UTC)
    user.status = UserStatus.REJECTED
    sp.reviewed_by = admin.id
    sp.reviewed_at = now
    sp.rejection_reason = payload.reason
    sp.review_note = payload.note

    log_action(
        db, action="admin.account_rejected", actor_user_id=admin.id, entity="user",
        entity_id=user.id, details={"reason": payload.reason},
    )
    db.commit()

    send_rejected_email(user.email, user.full_name, payload.reason)
    return _to_detail(db, user, sp)


@router.post("/{user_id}/request-info", response_model=AccountRequestDetail)
def request_more_info(
    user_id: uuid.UUID,
    payload: RequestInfoRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(UserRole.ADMIN)),
) -> AccountRequestDetail:
    user, sp = _get_request_or_404(db, user_id)

    user.status = UserStatus.NEEDS_INFO
    sp.info_request_message = payload.message
    sp.reviewed_by = admin.id
    sp.reviewed_at = datetime.now(UTC)

    log_action(
        db, action="admin.account_needs_info", actor_user_id=admin.id, entity="user",
        entity_id=user.id,
    )
    db.commit()

    send_needs_info_email(user.email, user.full_name, payload.message)
    return _to_detail(db, user, sp)
