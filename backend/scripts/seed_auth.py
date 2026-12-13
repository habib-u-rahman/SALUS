"""One-time seed script: creates the wards and the first admin account.
Admins never self-register (see Module 9 spec), so this is the only way
an admin account comes into existence. With --demo, also creates an
approved doctor/nurse/patient plus the four waiting staff requests shown
on the Figma "Account requests" mockup (screen 32), so the admin screens
have something to review without registering accounts by hand first.

Usage (from backend/, with the venv active and after `alembic upgrade head`):
    python scripts/seed_auth.py
    python scripts/seed_auth.py --demo

Belongs to: Module 9 Login & Role-Based Access / Module 10 Admin Panel.
"""

import argparse
import sys
from datetime import UTC, date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.modules.m08_dashboard.models.ward import Ward, WardKind  # noqa: E402
from app.modules.m09_auth_rbac.models.enums import (  # noqa: E402
    Gender,
    LicenceType,
    UserRole,
    UserStatus,
)
from app.modules.m09_auth_rbac.models.patient_profile import PatientProfile  # noqa: E402
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile  # noqa: E402
from app.modules.m09_auth_rbac.models.user import User  # noqa: E402
from app.modules.m09_auth_rbac.security import hash_password  # noqa: E402
from app.modules.m09_auth_rbac.services.account_checks import compute_checks  # noqa: E402

WARD_SEED = [
    ("ICU", "ICU", WardKind.ICU),
    ("Emergency", "ER", WardKind.EMERGENCY),
    ("Ward A - Surgery", "A", WardKind.WARD),
    ("Ward B - Medicine", "B", WardKind.WARD),
    ("Ward C - Paediatrics", "C", WardKind.WARD),
    ("Cardiology", "CARD", WardKind.DEPARTMENT),
    ("General Medicine", "GEN", WardKind.DEPARTMENT),
]


def seed_wards(db) -> dict[str, Ward]:
    wards: dict[str, Ward] = {}
    for name, code, kind in WARD_SEED:
        ward = db.query(Ward).filter(Ward.name == name).one_or_none()
        if ward is None:
            ward = Ward(name=name, code=code, kind=kind, is_active=True)
            db.add(ward)
            db.flush()
            print(f"Created ward: {name}")
        wards[name] = ward
    return wards


def seed_admin(db) -> User:
    if not settings.ADMIN_PASSWORD:
        raise SystemExit("Set ADMIN_PASSWORD in backend/.env before seeding.")
    admin = db.query(User).filter(User.email == settings.ADMIN_EMAIL).one_or_none()
    if admin is not None:
        print(f"Admin already exists: {admin.email}")
        return admin

    now = datetime.now(UTC)
    admin = User(
        full_name="Habib Ur Rahman",
        email=settings.ADMIN_EMAIL,
        mobile_number="+923001234550",
        password_hash=hash_password(settings.ADMIN_PASSWORD),
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
        email_verified_at=now,
        terms_accepted_at=now,
        password_changed_at=now,
    )
    db.add(admin)
    db.flush()
    print(f"Created admin: {admin.email}")
    return admin


def _seed_staff(
    db,
    admin: User,
    *,
    full_name: str,
    email: str,
    mobile: str,
    role: UserRole,
    licence_type: LicenceType,
    licence_number: str,
    ward: Ward,
    status: UserStatus,
    demo_password: str,
    approved: bool = False,
) -> User:
    existing = db.query(User).filter(User.email == email).one_or_none()
    if existing is not None:
        print(f"User already exists: {email}")
        return existing

    now = datetime.now(UTC)
    user = User(
        full_name=full_name,
        email=email,
        mobile_number=mobile,
        password_hash=hash_password(demo_password),
        role=role,
        status=status,
        email_verified_at=now,
        terms_accepted_at=now,
    )
    db.add(user)
    db.flush()

    checks = compute_checks(
        db,
        email=email,
        licence_type=licence_type,
        licence_number=licence_number,
        email_verified_at=now,
        exclude_user_id=user.id,
    )
    staff_profile = StaffProfile(
        user_id=user.id,
        licence_type=licence_type,
        licence_number=licence_number,
        ward_id=ward.id,
        checks=checks,
    )
    if approved:
        staff_profile.reviewed_by = admin.id
        staff_profile.reviewed_at = now
    db.add(staff_profile)
    db.flush()
    print(f"Created {role.value}: {email} ({'approved' if approved else status.value})")
    return user


def seed_demo(db, wards: dict[str, Ward], admin: User) -> None:
    if not settings.DEMO_PASSWORD:
        raise SystemExit("Set DEMO_PASSWORD in backend/.env before seeding --demo.")
    demo_password = settings.DEMO_PASSWORD

    _seed_staff(
        db, admin, full_name="Dr. Farhan Ali", email="farhan.ali@salus-hospital.pk",
        mobile="+923001234551", role=UserRole.DOCTOR, licence_type=LicenceType.PMDC,
        licence_number="4821-P", ward=wards["Ward B - Medicine"], status=UserStatus.ACTIVE,
        demo_password=demo_password, approved=True,
    )
    _seed_staff(
        db, admin, full_name="Nurse Sadia Batool", email="sadia.batool@salus-hospital.pk",
        mobile="+923001234552", role=UserRole.NURSE, licence_type=LicenceType.STAFF_ID,
        licence_number="N-1055", ward=wards["Ward B - Medicine"], status=UserStatus.ACTIVE,
        demo_password=demo_password, approved=True,
    )

    if db.query(User).filter(User.email == "ali.raza@example.com").one_or_none() is None:
        now = datetime.now(UTC)
        patient = User(
            full_name="Ali Raza",
            email="ali.raza@example.com",
            mobile_number="+923001234553",
            password_hash=hash_password(demo_password),
            role=UserRole.PATIENT,
            status=UserStatus.ACTIVE,
            email_verified_at=now,
            terms_accepted_at=now,
        )
        db.add(patient)
        db.flush()
        db.add(
            PatientProfile(user_id=patient.id, date_of_birth=date(1990, 5, 12), gender=Gender.MALE)
        )
        print("Created patient: ali.raza@example.com")

    # The four waiting requests from the Figma "Account requests" table.
    _seed_staff(
        db, admin, full_name="Dr. Ayesha Siddiqui", email="ayesha.siddiqui@salus-hospital.pk",
        mobile="+923001234554", role=UserRole.DOCTOR, licence_type=LicenceType.PMDC,
        licence_number="5120-PK", ward=wards["ICU"], status=UserStatus.PENDING_APPROVAL,
        demo_password=demo_password,
    )
    _seed_staff(
        db, admin, full_name="Dr. Kamran Yousaf", email="kamran.yousaf@salus-hospital.pk",
        mobile="+923001234555", role=UserRole.DOCTOR, licence_type=LicenceType.PMDC,
        licence_number="3381-PK", ward=wards["Ward A - Surgery"], status=UserStatus.PENDING_APPROVAL,
        demo_password=demo_password,
    )
    _seed_staff(
        db, admin, full_name="Hina Shah", email="hina.shah@salus-hospital.pk",
        mobile="+923001234556", role=UserRole.NURSE, licence_type=LicenceType.STAFF_ID,
        licence_number="N-1904", ward=wards["Ward B - Medicine"], status=UserStatus.PENDING_APPROVAL,
        demo_password=demo_password,
    )
    _seed_staff(
        # Deliberately invalid staff ID (fails the licence_format check) so the
        # admin screen demonstrates the "Licence not found" label (Part D).
        db, admin, full_name="Bilal Ahmed", email="bilal.ahmed@salus-hospital.pk",
        mobile="+923001234557", role=UserRole.NURSE, licence_type=LicenceType.STAFF_ID,
        licence_number="INVALID-ID", ward=wards["Emergency"], status=UserStatus.PENDING_APPROVAL,
        demo_password=demo_password,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="also create demo accounts and requests")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        wards = seed_wards(db)
        admin = seed_admin(db)
        db.commit()
        if args.demo:
            seed_demo(db, wards, admin)
            db.commit()
        print("Seeding complete.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
