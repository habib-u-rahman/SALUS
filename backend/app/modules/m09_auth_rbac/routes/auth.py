"""Register, login, token refresh, verify email, and forgot/reset
password endpoints - Figma screens 01-08.

Belongs to: Module 9 Login & Role-Based Access.
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m08_dashboard.models.ward import Ward
from app.modules.m09_auth_rbac import rate_limit
from app.modules.m09_auth_rbac.models.email_code import EmailCode
from app.modules.m09_auth_rbac.models.enums import (
    EmailCodePurpose,
    Gender,
    LicenceType,
    UserRole,
    UserStatus,
)
from app.modules.m09_auth_rbac.models.password_reset_token import PasswordResetToken
from app.modules.m09_auth_rbac.models.patient_profile import PatientProfile
from app.modules.m09_auth_rbac.models.refresh_token import RefreshToken
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.schemas.auth import (
    AuthOptionsResponse,
    DoctorRegister,
    ForgotPasswordRequest,
    GenericMessageResponse,
    LoginRequest,
    LogoutRequest,
    NurseRegister,
    PatientRegister,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    ResendCodeRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserSummary,
    VerifyEmailRequest,
    VerifyEmailResponse,
    WardOption,
)
from app.modules.m09_auth_rbac.security import (
    constant_time_equals,
    create_access_token,
    create_refresh_token_value,
    generate_email_code,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.modules.m09_auth_rbac.services.account_checks import compute_checks
from app.modules.m09_auth_rbac.services.email import (
    send_account_under_review_email,
    send_password_changed_email,
    send_reset_link_email,
    send_verification_code_email,
)
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request | None) -> str | None:
    if request is None or request.client is None:
        return None
    return request.client.host


def _user_summary(db: Session, user: User) -> UserSummary:
    ward_name = None
    if user.staff_profile is not None:
        ward = db.get(Ward, user.staff_profile.ward_id)
        ward_name = ward.name if ward else None
    return UserSummary(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role.value,
        status=user.status.value,
        ward=ward_name,
    )


def _issue_token_pair(
    db: Session, user: User, remember_me: bool, request: Request | None
) -> TokenResponse:
    access_token, expires_in = create_access_token(str(user.id), user.role.value)
    raw_refresh = create_refresh_token_value()
    days = settings.REFRESH_TOKEN_REMEMBER_ME_DAYS if remember_me else settings.REFRESH_TOKEN_DAYS
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=datetime.now(UTC) + timedelta(days=days),
            user_agent=request.headers.get("user-agent") if request else None,
            ip_address=_client_ip(request),
            remember_me=remember_me,
        )
    )
    db.flush()
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=expires_in,
        user=_user_summary(db, user),
    )


def _create_and_send_verification_code(db: Session, user: User) -> None:
    db.query(EmailCode).filter(
        EmailCode.user_id == user.id,
        EmailCode.purpose == EmailCodePurpose.VERIFY_EMAIL,
        EmailCode.used_at.is_(None),
    ).update({"used_at": datetime.now(UTC)})
    code = generate_email_code()
    db.add(
        EmailCode(
            user_id=user.id,
            purpose=EmailCodePurpose.VERIFY_EMAIL,
            code_hash=hash_token(code),
            expires_at=datetime.now(UTC) + timedelta(minutes=settings.EMAIL_CODE_MINUTES),
        )
    )
    db.flush()
    send_verification_code_email(user.email, user.full_name, code)


@router.get("/options", response_model=AuthOptionsResponse)
def get_auth_options(db: Session = Depends(get_db)) -> AuthOptionsResponse:
    wards = db.query(Ward).filter(Ward.is_active.is_(True)).order_by(Ward.name).all()
    options = [WardOption.model_validate(w) for w in wards]
    return AuthOptionsResponse(genders=[g.value for g in Gender], departments=options, wards=options)


@router.post("/register", response_model=RegisterResponse, status_code=201)
def register(
    payload: RegisterRequest, request: Request, db: Session = Depends(get_db)
) -> RegisterResponse:
    if db.query(User).filter(User.email == payload.email).first() is not None:
        raise AppError(
            "email_taken",
            "An account with this email already exists.",
            409,
            fields={"email": "This email is already registered."},
        )
    if db.query(User).filter(User.mobile_number == payload.mobile_number).first() is not None:
        raise AppError(
            "mobile_taken",
            "An account with this mobile number already exists.",
            409,
            fields={"mobile_number": "This mobile number is already registered."},
        )

    role = {
        PatientRegister: UserRole.PATIENT,
        DoctorRegister: UserRole.DOCTOR,
        NurseRegister: UserRole.NURSE,
    }[type(payload)]

    ward_id = None
    licence_type = None
    licence_number = None
    if isinstance(payload, DoctorRegister):
        ward_id, licence_type, licence_number = payload.department_id, LicenceType.PMDC, payload.pmdc_number
    elif isinstance(payload, NurseRegister):
        ward_id, licence_type, licence_number = payload.ward_id, LicenceType.STAFF_ID, payload.staff_id

    if ward_id is not None:
        ward = db.get(Ward, ward_id)
        if ward is None or not ward.is_active:
            field_name = "department_id" if isinstance(payload, DoctorRegister) else "ward_id"
            raise AppError(
                "invalid_ward",
                "Select a valid department/ward.",
                422,
                fields={field_name: "Not found or inactive."},
            )
        if (
            db.query(StaffProfile)
            .filter(StaffProfile.licence_number == licence_number.strip().upper())
            .first()
            is not None
        ):
            field_name = "pmdc_number" if isinstance(payload, DoctorRegister) else "staff_id"
            raise AppError(
                "licence_taken",
                "This licence/staff ID is already registered.",
                409,
                fields={field_name: "Already registered."},
            )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        mobile_number=payload.mobile_number,
        password_hash=hash_password(payload.password),
        role=role,
        status=UserStatus.PENDING_VERIFICATION,
        terms_accepted_at=datetime.now(UTC),
    )
    db.add(user)
    db.flush()

    if isinstance(payload, PatientRegister):
        db.add(
            PatientProfile(
                user_id=user.id, date_of_birth=payload.date_of_birth, gender=payload.gender
            )
        )
    else:
        db.add(
            StaffProfile(
                user_id=user.id,
                licence_type=licence_type,
                licence_number=licence_number.strip().upper(),
                ward_id=ward_id,
                checks={},
            )
        )

    code = generate_email_code()
    db.add(
        EmailCode(
            user_id=user.id,
            purpose=EmailCodePurpose.VERIFY_EMAIL,
            code_hash=hash_token(code),
            expires_at=datetime.now(UTC) + timedelta(minutes=settings.EMAIL_CODE_MINUTES),
        )
    )

    log_action(
        db,
        action="auth.register",
        actor_user_id=user.id,
        entity="user",
        entity_id=user.id,
        details={"role": role.value},
        ip_address=_client_ip(request),
    )
    db.commit()

    send_verification_code_email(user.email, user.full_name, code)

    return RegisterResponse(
        user_id=user.id,
        email=user.email,
        status=user.status.value,
        resend_available_in=settings.RESEND_CODE_COOLDOWN_SECONDS,
    )


@router.post("/verify-email", response_model=VerifyEmailResponse)
def verify_email(
    payload: VerifyEmailRequest, request: Request, db: Session = Depends(get_db)
) -> VerifyEmailResponse:
    invalid_code_error = AppError("invalid_code", "This code is invalid or has expired.", 400)

    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or user.status != UserStatus.PENDING_VERIFICATION:
        raise invalid_code_error

    email_code = (
        db.query(EmailCode)
        .filter(
            EmailCode.user_id == user.id,
            EmailCode.purpose == EmailCodePurpose.VERIFY_EMAIL,
            EmailCode.used_at.is_(None),
        )
        .order_by(EmailCode.created_at.desc())
        .first()
    )
    now = datetime.now(UTC)
    if email_code is None or email_code.expires_at < now:
        raise invalid_code_error
    if email_code.attempts >= settings.EMAIL_CODE_MAX_ATTEMPTS:
        raise AppError("code_locked", "Too many attempts. Please request a new code.", 400)

    if not constant_time_equals(email_code.code_hash, hash_token(payload.code)):
        email_code.attempts += 1
        db.commit()
        raise invalid_code_error

    email_code.used_at = now
    user.email_verified_at = now

    if user.role == UserRole.PATIENT:
        user.status = UserStatus.ACTIVE
        db.flush()
        tokens = _issue_token_pair(db, user, remember_me=False, request=request)
        log_action(
            db, action="auth.email_verified", actor_user_id=user.id, entity="user", entity_id=user.id
        )
        db.commit()
        return VerifyEmailResponse(status=user.status.value, next="patient_home", **tokens.model_dump())

    user.status = UserStatus.PENDING_APPROVAL
    staff_profile = user.staff_profile
    checks = compute_checks(
        db,
        email=user.email,
        licence_type=staff_profile.licence_type,
        licence_number=staff_profile.licence_number,
        email_verified_at=user.email_verified_at,
        exclude_user_id=user.id,
    )
    staff_profile.checks = checks
    log_action(
        db,
        action="auth.email_verified",
        actor_user_id=user.id,
        entity="user",
        entity_id=user.id,
        details={"checks": checks},
    )
    db.commit()

    licence_label = (
        "PMDC registration number" if staff_profile.licence_type == LicenceType.PMDC else "Staff ID"
    )
    send_account_under_review_email(user.email, user.full_name, licence_label)
    return VerifyEmailResponse(status=user.status.value, next="account_under_review")


@router.post("/resend-code", response_model=GenericMessageResponse)
def resend_code(payload: ResendCodeRequest, db: Session = Depends(get_db)) -> GenericMessageResponse:
    generic = GenericMessageResponse(
        message="If an account needs verification, a new code has been sent."
    )
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or user.status != UserStatus.PENDING_VERIFICATION:
        return generic

    key = f"resend_code:{user.email}"
    rate_limit.enforce_cooldown(key, settings.RESEND_CODE_COOLDOWN_SECONDS, code="resend_too_soon")
    rate_limit.enforce_hourly_cap(key, settings.RESEND_CODE_MAX_PER_HOUR)
    rate_limit.record_hit(key)

    _create_and_send_verification_code(db, user)
    db.commit()
    return generic


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    return _login(db, email=payload.email, password=payload.password, remember_me=payload.remember_me, request=request)


@router.post("/token", response_model=TokenResponse)
def login_oauth2(
    request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
) -> TokenResponse:
    """Same login logic bound to OAuth2PasswordRequestForm, so Swagger's
    "Authorize" button (which POSTs username/password here) works."""
    return _login(db, email=form.username.lower(), password=form.password, remember_me=False, request=request)


def _login(db: Session, *, email: str, password: str, remember_me: bool, request: Request) -> TokenResponse:
    invalid_credentials = AppError("invalid_credentials", "Incorrect email or password.", 401)
    now = datetime.now(UTC)

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise invalid_credentials

    if user.locked_until is not None and user.locked_until > now:
        minutes_left = max(1, int((user.locked_until - now).total_seconds() // 60) + 1)
        raise AppError(
            "account_locked",
            "Too many failed attempts. Please try again later.",
            423,
            extra={"minutes_left": minutes_left},
        )

    if not verify_password(password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= settings.LOGIN_MAX_FAILED_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
            log_action(
                db, action="auth.account_locked", actor_user_id=user.id, entity="user",
                entity_id=user.id, ip_address=_client_ip(request),
            )
            db.commit()
            raise AppError(
                "account_locked",
                "Too many failed attempts. Please try again later.",
                423,
                extra={"minutes_left": settings.LOGIN_LOCKOUT_MINUTES},
            )
        log_action(
            db, action="auth.login_failed", actor_user_id=user.id, entity="user",
            entity_id=user.id, ip_address=_client_ip(request),
        )
        db.commit()
        raise invalid_credentials

    user.failed_login_count = 0
    user.locked_until = None

    if user.status == UserStatus.PENDING_VERIFICATION:
        _create_and_send_verification_code(db, user)
        db.commit()
        raise AppError(
            "email_not_verified", "Please verify your email first.", 403, extra={"email": user.email}
        )

    if user.status == UserStatus.PENDING_APPROVAL:
        db.commit()
        raise AppError(
            "account_under_review", "Your account is awaiting administrator approval.", 403
        )

    if user.status == UserStatus.NEEDS_INFO:
        message = user.staff_profile.info_request_message if user.staff_profile else None
        db.commit()
        raise AppError(
            "account_needs_info",
            message or "An administrator needs more information from you.",
            403,
            extra={"admin_message": message},
        )

    if user.status == UserStatus.REJECTED:
        reason = user.staff_profile.rejection_reason if user.staff_profile else None
        db.commit()
        raise AppError(
            "account_rejected", reason or "Your account request was rejected.", 403,
            extra={"reason": reason},
        )

    if user.status == UserStatus.SUSPENDED:
        db.commit()
        raise AppError("account_suspended", "Your account has been suspended.", 403)

    user.last_login_at = now
    tokens = _issue_token_pair(db, user, remember_me, request)
    log_action(
        db, action="auth.login_success", actor_user_id=user.id, entity="user",
        entity_id=user.id, ip_address=_client_ip(request),
    )
    db.commit()
    return tokens


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(
    payload: RefreshRequest, request: Request, db: Session = Depends(get_db)
) -> TokenResponse:
    invalid_refresh = AppError(
        "invalid_refresh_token", "Your session has expired. Please sign in again.", 401
    )
    now = datetime.now(UTC)
    token_row = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_token(payload.refresh_token)).first()
    if token_row is None:
        raise invalid_refresh

    if token_row.revoked_at is not None:
        db.query(RefreshToken).filter(
            RefreshToken.user_id == token_row.user_id, RefreshToken.revoked_at.is_(None)
        ).update({"revoked_at": now})
        log_action(
            db, action="auth.refresh_token_reuse_detected", actor_user_id=token_row.user_id,
            entity="refresh_token", entity_id=token_row.id, ip_address=_client_ip(request),
        )
        db.commit()
        raise invalid_refresh

    if token_row.expires_at < now:
        raise invalid_refresh

    user = db.get(User, token_row.user_id)
    if user is None or user.status != UserStatus.ACTIVE:
        raise invalid_refresh

    token_row.revoked_at = now
    new_tokens = _issue_token_pair(db, user, remember_me=token_row.remember_me, request=request)
    new_row = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_token(new_tokens.refresh_token)).first()
    token_row.replaced_by_id = new_row.id
    db.commit()
    return new_tokens


@router.post("/logout", response_model=GenericMessageResponse)
def logout(payload: LogoutRequest, db: Session = Depends(get_db)) -> GenericMessageResponse:
    db.query(RefreshToken).filter(
        RefreshToken.token_hash == hash_token(payload.refresh_token), RefreshToken.revoked_at.is_(None)
    ).update({"revoked_at": datetime.now(UTC)})
    db.commit()
    return GenericMessageResponse(message="Signed out.")


@router.post("/logout-all", response_model=GenericMessageResponse)
def logout_all(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> GenericMessageResponse:
    db.query(RefreshToken).filter(
        RefreshToken.user_id == current_user.id, RefreshToken.revoked_at.is_(None)
    ).update({"revoked_at": datetime.now(UTC)})
    db.commit()
    return GenericMessageResponse(message="Signed out of all sessions.")


@router.post("/forgot-password", response_model=GenericMessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest, db: Session = Depends(get_db)
) -> GenericMessageResponse:
    generic = GenericMessageResponse(message="If an account exists, a reset link has been sent.")
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or user.status in (UserStatus.REJECTED, UserStatus.SUSPENDED):
        return generic

    key = f"forgot_password:{user.email}"
    rate_limit.enforce_hourly_cap(key, settings.FORGOT_PASSWORD_MAX_PER_HOUR)
    rate_limit.record_hit(key)

    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None)
    ).update({"used_at": datetime.now(UTC)})

    raw_token = generate_opaque_token()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + timedelta(minutes=settings.PASSWORD_RESET_TOKEN_MINUTES),
        )
    )
    db.commit()

    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}"
    send_reset_link_email(user.email, user.full_name, reset_url)
    return generic


@router.get("/reset-password/validate", response_model=GenericMessageResponse)
def validate_reset_password_token(
    token: str, db: Session = Depends(get_db)
) -> GenericMessageResponse:
    row = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == hash_token(token)).first()
    now = datetime.now(UTC)
    if row is None or row.used_at is not None or row.expires_at < now:
        raise AppError("invalid_or_expired", "This link is invalid or has expired.", 400)
    return GenericMessageResponse(message="This link is valid.")


@router.post("/reset-password", response_model=GenericMessageResponse)
def reset_password(
    payload: ResetPasswordRequest, db: Session = Depends(get_db)
) -> GenericMessageResponse:
    invalid = AppError("invalid_or_expired", "This link is invalid or has expired.", 400)
    now = datetime.now(UTC)

    row = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == hash_token(payload.token)).first()
    if row is None or row.used_at is not None or row.expires_at < now:
        raise invalid

    user = db.get(User, row.user_id)
    if user is None:
        raise invalid

    if verify_password(payload.new_password, user.password_hash):
        raise AppError(
            "same_as_old",
            "Your new password must be different from your previous one.",
            400,
            fields={"new_password": "Must differ from your current password."},
        )

    user.password_hash = hash_password(payload.new_password)
    user.password_changed_at = now
    user.failed_login_count = 0
    user.locked_until = None
    row.used_at = now

    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None)
    ).update({"revoked_at": now})

    log_action(db, action="auth.password_reset", actor_user_id=user.id, entity="user", entity_id=user.id)
    db.commit()

    send_password_changed_email(user.email, user.full_name)
    return GenericMessageResponse(message="Your password has been reset. Please sign in again.")
