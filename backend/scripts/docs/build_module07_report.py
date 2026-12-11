"""Generates docs/reports/SALUS_Module07_Patient_Portal.docx: the Word
report for Module 7 Patient Portal (backend), plus the minimum Module 4
RiskBridge and Module 3 Prescription Recognition slices it needed - title
page, Figma screen mapping, database design with an ER diagram, four flow
diagrams (add-by-photo, recheck/warnings, reminders/missed doses, family
invite), interaction-checking explanation, privacy/safety decisions, API
reference, file walkthrough (from git diff), real pytest/coverage output,
run instructions, limitations, and viva questions.

Run from backend/, with the venv active and after the test suite has been
run at least once:
    python scripts/docs/build_module07_report.py

Belongs to: Module 7 Patient Portal (report tooling only - never imported
by the running app).
"""

import sys
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Cm, Pt
from report_helpers import (
    DOCS_DIR,
    NAVY_HEX,
    REPORTS_DIR,
    add_heading,
    add_table,
    add_title_page,
    arrow,
    box,
    changed_files,
    draw_flow_diagram,
    run,
    set_base_style,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

DIAGRAMS_DIR = DOCS_DIR / "diagrams" / "module07"


# ---------------------------------------------------------------------------
# Diagrams
# ---------------------------------------------------------------------------


def draw_er_diagram(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(14, 9))
    ax.set_xlim(0, 13.5)
    ax.set_ylim(0, 9)
    ax.axis("off")

    boxes = {
        "users\n(existing)": (0.3, 7.3, 2.6, 1.0),
        "patients\n(existing)": (5.3, 7.3, 2.6, 1.0),
        "family_links": (10.3, 7.3, 2.6, 1.0),
        "medications": (0.3, 5.2, 2.6, 1.0),
        "medicine_scans": (5.3, 5.2, 2.6, 1.0),
        "notifications": (10.3, 5.2, 2.6, 1.0),
        "medication_warnings": (0.2, 3.1, 2.8, 1.0),
        "reminders": (5.3, 3.1, 2.6, 1.0),
        "scheduled_doses": (5.3, 1.0, 2.8, 1.0),
    }
    positions = {}
    for name, (x, y, w, h) in boxes.items():
        fc = "#F2F4F7" if "existing" in name else "white"
        box(ax, (x, y), w, h, name, fontweight="bold", fc=fc)
        positions[name] = (x, y, w, h)

    def anchor(name, side, frac=0.5):
        x, y, w, h = positions[name]
        return {
            "top": (x + w * frac, y + h), "bottom": (x + w * frac, y),
            "left": (x, y + h * frac), "right": (x + w, y + h * frac),
        }[side]

    edges = [
        (anchor("medications", "top"), anchor("patients\n(existing)", "bottom", 0.2), "patient_id"),
        (anchor("medications", "top", 0.8), anchor("users\n(existing)", "bottom", 0.8), "prescriber_user_id,\nadded_by_user_id"),
        (anchor("medications", "right"), anchor("medicine_scans", "left"), "scan_id\n(nullable)"),
        (anchor("medicine_scans", "top"), anchor("patients\n(existing)", "bottom", 0.7), "patient_id"),
        (anchor("medication_warnings", "top"), anchor("medications", "bottom", 0.2), "medication_a_id,\nmedication_b_id (nullable)"),
        (anchor("reminders", "left"), anchor("medications", "right"), "medication_id"),
        (anchor("scheduled_doses", "top", 0.3), anchor("reminders", "bottom", 0.3), "reminder_id\n(nullable - PRN log)"),
        (anchor("scheduled_doses", "left"), anchor("medications", "bottom", 0.8), "medication_id"),
        (anchor("family_links", "left"), anchor("patients\n(existing)", "right"), "patient_id (cared-for)"),
    ]
    for start, end, label in edges:
        arrow(ax, start, end)
        mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        ax.text(mx, my, label, ha="center", va="center", fontsize=6.5, color=f"#{NAVY_HEX}",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.4})

    ax.set_title(
        "Module 7 database - users/patients are existing Module 9/1 tables; everything "
        "else is new this task",
        fontsize=10.5, color=f"#{NAVY_HEX}",
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


ADD_BY_PHOTO_STEPS = [
    "Patient takes a photo\n(Figma 11)", "POST /medicine-scans\n(multipart upload)",
    "Pillow verifies it is a\nreal JPG/PNG (not just\nthe extension)",
    "Saved under a random\nfilename, never the\noriginal", "DemoRecognizer: OCR +\nbrand-table match",
    "Candidates shown for\nconfirm/edit (Figma 12)", "POST /medicines with\nscan_id -> scan confirmed",
]

RECHECK_STEPS = [
    "Medicine added,\nedited, or stopped", "recheck_patient_medicines()",
    "Check pairwise\ninteractions (CSV)", "Check duplicate\ningredients",
    "Check allergy matches\n(Module 1)", "Upsert/resolve\nMedicationWarning rows",
    "Recompute each\nmedicine's current_safety",
]

REMINDER_STEPS = [
    "Scheduler tick\n(every 5 min)", "generate_due_doses()\n(next 24h, idempotent)",
    "notify_due_doses()\n(once per dose/recipient)", "Patient taps Taken/Skip\n(Figma 14)",
    "mark_missed_doses()\n(2h past due)", "Notify patient + family\nwith can_get_reminders",
]

FAMILY_INVITE_STEPS = [
    "Owner enters a contact\n(email/mobile, Figma 16)", "Match against an active\npatient account",
    "Always the same generic\n\"invite sent\" response", "FamilyLink row created\n(status=invited)",
    "Email + in-app\nnotification (hashed token)", "Recipient accepts or\ndeclines",
    "Link becomes\nactive/declined",
]


def describe_file(path: str) -> str:
    overrides = {
        "backend/app/core/config.py": "Adds RECOGNIZER, MEDICINE_SCAN_MAX_MB, FAMILY_INVITE_EXPIRE_DAYS, PORTAL_TIMEZONE.",
        "backend/app/db/models_registry.py": "Registers every new Module 7/4/3 model.",
        "backend/app/main.py": "Mounts the 7 new m07 routers; starts the APScheduler on lifespan.",
        "backend/app/modules/m08_dashboard/models/patient.py": "Adds PatientStatus.OUTPATIENT; ward_id now nullable (a portal patient has no ward).",
        "backend/app/modules/m08_dashboard/services/patients.py": "get_or_create_portal_patient() and add_dependent().",
        "backend/app/modules/m09_auth_rbac/permissions.py": "check_portal_access()/require_portal_access() - the me-vs-family rule.",
        "backend/app/scheduler/jobs.py": "Wires generate_due_doses/notify_due_doses/mark_missed_doses onto AsyncIOScheduler.",
        "backend/pyproject.toml": "Adds File()/Form() to ruff's extend-immutable-calls.",
        "backend/app/modules/m03_prescription_recognition/models/prescription.py": "Deleted - replaced by medicine_scan.py (a scan also covers a plain box/strip photo).",
        "backend/app/modules/m07_patient_portal/models/dose_log.py": "Deleted - merged with the old ReminderLog into one scheduled_doses table.",
        "backend/scripts/seed_portal.py": "Seeds Ayesha Khan: 5 medicines, reminders, a week of doses at 91%/30-of-33, family.",
        "data/pk_brand_map.csv": "40 Pakistani brand-to-generic rows (demo; verify against DRAP before clinical use).",
        "data/interactions_demo.csv": "12 hand-curated drug-pair interactions, including ibuprofen+aspirin (Figma 13).",
        "docs/api/m07-patient-portal.md": "Endpoint reference for every route in this task.",
        "docs/api/README.md": "Updated index row for this module's doc.",
    }
    if path in overrides:
        return overrides[path]
    if "/models/" in path:
        return "SQLAlchemy model."
    if "/schemas/" in path:
        return "Pydantic request/response schemas."
    if "/routes/" in path:
        return "FastAPI route handlers."
    if "/services/" in path:
        return "Service-layer helper functions."
    if "/vision/" in path:
        return "Module 3 recognizer interface/implementation."
    if "migrations/versions" in path:
        return "Alembic migration: 7 new tables + patients.ward_id nullable + patient_status.OUTPATIENT."
    if path.startswith("backend/tests/"):
        return "Automated tests."
    return "Changed as part of this task."


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def build() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)

    print("Drawing ER diagram...")
    er_path = DIAGRAMS_DIR / "er_diagram.png"
    draw_er_diagram(er_path)

    print("Drawing flow diagrams...")
    photo_path = DIAGRAMS_DIR / "flow_add_by_photo.png"
    draw_flow_diagram(ADD_BY_PHOTO_STEPS, "Add a medicine by photo (Figma 11, 12)", photo_path)
    recheck_path = DIAGRAMS_DIR / "flow_recheck.png"
    draw_flow_diagram(RECHECK_STEPS, "Safety recheck after any medicine change", recheck_path)
    reminder_path = DIAGRAMS_DIR / "flow_reminders.png"
    draw_flow_diagram(REMINDER_STEPS, "Reminders, dose generation, and missed doses (Figma 14)", reminder_path)
    family_path = DIAGRAMS_DIR / "flow_family_invite.png"
    draw_flow_diagram(FAMILY_INVITE_STEPS, "Family invite, accept/decline (Figma 16)", family_path)

    print("Running pytest with coverage (this runs the real suite)...")
    pytest_output = run(
        [sys.executable, "-m", "pytest",
         "--cov=app/modules/m07_patient_portal",
         "--cov=app/modules/m04_riskbridge",
         "--cov=app/modules/m03_prescription_recognition",
         "--cov-report=term-missing", "-q"]
    )
    ruff_output = run([sys.executable, "-m", "ruff", "check", "."])
    files = changed_files()

    doc = Document()
    set_base_style(doc)
    add_title_page(
        doc, subtitle="Module 7: Patient Portal (Backend)",
        date_str=date.today().isoformat(),
    )

    # 1. Summary
    add_heading(doc, "1. Summary", level=1)
    doc.add_paragraph(
        "The Patient Portal is where a patient (or a family member looking after them) "
        "manages their own medicines outside the hospital: a combined medicine list from "
        "every source (self-added, doctor-prescribed, photographed), continuous safety "
        "checking across that whole list, reminders with adherence tracking, and linking a "
        "family member's account to help - including a child dependent with no account of "
        "their own."
    )
    doc.add_paragraph(
        "Three modules meet here. Module 7 (Patient Portal) owns everything in this report "
        "except two slices it cannot exist without: the minimum Module 4 RiskBridge "
        "medicine/warning model and interaction-checking engine, and the minimum Module 3 "
        "photo-recognition model and a demo recognizer standing in for the real one. Both "
        "are built behind the exact interfaces their own modules will extend later - "
        "InteractionProvider for Module 4's real DDInter integration, Recognizer for Module "
        "3's real CNN/OCR - so neither module's eventual owner has to touch this module's "
        "code to plug in the real thing."
    )
    doc.add_paragraph(
        "This report covers the backend implementation only: database design, every "
        "endpoint, the safety-check/reminder/family logic behind them, and the automated "
        "test suite that proves it all behaves as described - including one real bug the "
        "test suite caught and fixed before it shipped."
    )

    # 2. Figma mapping
    add_heading(doc, "2. Figma screen -> backend mapping", level=1)
    add_table(
        doc, ["Figma screen", "Endpoint(s)"],
        [
            ["09 Portal home", "GET /portal/home(+ /patients/{id}/home)"],
            ["10 Medicine list / detail", "GET/PATCH /portal/medicines..., GET /portal/prescribers"],
            ["11 Add by photo", "POST /portal/medicine-scans..., GET .../image, .../discard"],
            ["12 Confirm scanned medicine", "GET /portal/medicine-scans/{id}, POST /portal/medicines (scan_id), /medicine-search, /options"],
            ["13 Safety warning detail", "GET /portal/warnings..., POST .../acknowledge"],
            ["14 Reminders / adherence", "/portal/reminders, /doses/today, /doses/{id}/taken|skip, /doses/log, /adherence/week, /doses/history"],
            ["16 Family", "/portal/family, /family/invites..., /family/dependents, DELETE /family/links/{id}"],
        ],
        widths=[5, 13],
    )

    # 3. Database design
    add_heading(doc, "3. Database design", level=1)
    doc.add_paragraph(
        "Every table inherits TimestampMixin (id: UUID primary key, created_at, "
        "updated_at). users and patients are existing Module 9/Module 1 tables - "
        "patients.ward_id was made nullable and PatientStatus gained OUTPATIENT, since a "
        "portal patient has no ward or bed."
    )
    doc.add_picture(str(er_path), width=Cm(17.5))
    doc.add_paragraph(
        "Two foreign keys to users are omitted above to keep the diagram legible: "
        "notifications.user_id and family_links.owner_user_id - both are plain FKs -> users, "
        "listed in the table below."
    )
    db_tables = [
        ("medications", [
            ("brand_name, generic_name, rxcui, strength, form", "-", "from manual entry, a doctor's record, or a scan"),
            ("frequency, timing, frequency_note", "enum + text", "\"Twice daily, with meals\""),
            ("prescriber_type", "enum: self/salus_doctor/external", "decides edit permission and the \"prescribed by\" label"),
            ("status, source, scan_id", "enum + enum + nullable FK", "active/stopped; manual/photo_box/photo_prescription/hospital"),
            ("current_safety", "enum: safe/check/unsafe/unknown", "recomputed by recheck_patient_medicines, never set directly"),
        ]),
        ("medication_warnings", [
            ("medication_a_id, medication_b_id", "FK, b nullable", "a<b by id string for a pair warning; b null for a single-drug (allergy) warning"),
            ("kind, severity, status", "enums", "interaction/duplicate_ingredient/allergy; minor/moderate/major; open/acknowledged/resolved"),
            ("what_it_means, what_you_can_do, get_help_if, sources", "text/JSONB", "Figma 13's plain-language panel, verbatim"),
        ]),
        ("medicine_scans", [
            ("kind, status", "enums", "box_or_strip/prescription; uploaded/read/needs_manual_entry/confirmed/discarded"),
            ("image_path, extracted", "text, JSONB", "local disk path (never public); recognizer candidates"),
        ]),
        ("reminders", [
            ("medication_id", "FK, 1:1 in practice", "one active reminder per medicine"),
            ("times, days_of_week", "JSONB list[str], JSONB list[int]", "[\"08:30\",\"20:30\"]; default every day"),
        ]),
        ("scheduled_doses", [
            ("reminder_id", "FK, nullable", "null for a manually-logged/PRN dose"),
            ("due_at, status, responded_at", "-", "due/taken/missed/skipped"),
            ("unique(reminder_id, due_at)", "constraint", "makes dose generation idempotent"),
        ]),
        ("notifications", [
            ("kind", "enum", "dose_due/dose_missed/warning_new/family_invite/family_dose_due"),
            ("data, read_at", "JSONB, nullable", "e.g. {\"scheduled_dose_id\": ...} for de-duplication"),
        ]),
        ("family_links", [
            ("owner_user_id, patient_id", "FK, FK", "the helper; the cared-for patient"),
            ("relationship_", "mapped to column \"relationship\"", "Python attr renamed to avoid shadowing SQLAlchemy's relationship()"),
            ("status", "enum: invited/active/declined/removed", "-"),
            ("invite_token_hash", "nullable, hashed only", "same pattern as Module 9's password-reset tokens"),
        ]),
    ]
    for table_name, rows in db_tables:
        doc.add_paragraph()
        p = doc.add_paragraph()
        p.add_run(table_name).bold = True
        add_table(doc, ["Column(s)", "Type/rule", "Why"], rows)

    # 4. Flows
    add_heading(doc, "4. How data flows", level=1)
    doc.add_paragraph("Add a medicine by photo:")
    doc.add_picture(str(photo_path), width=Cm(17))
    doc.add_paragraph("Safety recheck - runs after every add/edit/stop:")
    doc.add_picture(str(recheck_path), width=Cm(17))
    doc.add_paragraph("Reminders, dose generation, and missed doses - the scheduler's three jobs, every 5 minutes:")
    doc.add_picture(str(reminder_path), width=Cm(17))
    doc.add_paragraph("Family invite:")
    doc.add_picture(str(family_path), width=Cm(17))

    # 5. Interaction checking
    add_heading(doc, "5. Interaction checking, explained", level=1)
    doc.add_paragraph(
        "recheck_patient_medicines() (app/modules/m04_riskbridge/services/safety_check.py) "
        "runs three passes over a patient's active medicines: pairwise interactions, "
        "duplicate ingredients (two brands, same generic - e.g. Panadol and Calpol, both "
        "paracetamol), and allergy matches against Module 1's patient_allergies. Each pass "
        "opens, updates, or reopens a MedicationWarning; anything no longer found this run "
        "is resolved. Each medicine's current_safety is then recomputed from its own open "
        "warnings only."
    )
    doc.add_paragraph(
        "Why not RxNav: the Figma mock cites \"RxNav\" as the interaction source, but NLM "
        "switched off RxNav's drug interaction API on 2 January 2024 - it cannot be used. "
        "InteractionProvider (services/interactions.py) is a small Protocol with one method, "
        "check_pair(generic_a, generic_b); LocalInteractionProvider implements it by reading "
        "data/interactions_demo.csv, 12 hand-curated pairs including ibuprofen+aspirin - "
        "Figma 13's exact \"Brufen and Disprin may not be safe together\" scenario. Module 4 "
        "will add a DDInterProvider behind the same protocol; recheck_patient_medicines only "
        "ever calls .check_pair(), so swapping providers needs no change here. The Figma "
        "source label should read \"SALUS (DDInter)\" once that lands, not \"RxNav\"."
    )
    doc.add_paragraph(
        "A bug the test suite caught: current_safety was recomputed from a query "
        "(still_relevant) that ran before the warnings just written in the same call had "
        "been flushed to the database. The app's sessions are autoflush=False "
        "(app/db/session.py), so a brand-new major warning could leave its medicine marked "
        "safe. Fixed with one explicit db.flush() between writing the warnings and "
        "re-querying them."
    )

    # 6. Privacy/safety decisions
    add_heading(doc, "6. Privacy and safety decisions", level=1)
    for line in [
        "A family invite always returns the same generic message whether or not the "
        "contact has a SALUS account - it cannot be used to discover who has an account.",
        "An invite's accept token is stored only hashed (invite_token_hash); the plaintext "
        "is delivered once by email and once in a Notification's data, never returned by "
        "any list endpoint.",
        "A family member with an active link can always read a real patient's medicines, "
        "but can never write them - only the patient themself can change their own "
        "medicines. Write access for a dependent is the one exception, since nobody else "
        "can act for a child with no account.",
        "An uploaded scan is verified as a real JPG/PNG by opening it with Pillow "
        "(Image.verify()), not by trusting its extension or declared content-type, and is "
        "saved under a random UUID filename - the original filename is never trusted or "
        "kept.",
        "A scan's photo is only ever streamed back to its own patient or an authorised "
        "family member (GET /medicine-scans/{id}/image, via check_portal_access) - never a "
        "public URL.",
        "Staff (doctor/nurse/admin) get 403 on every portal route - Module 8's dashboard is "
        "where they see medicines clinically; this module is the patient's own view.",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    # 7. API reference
    add_heading(doc, "7. API reference", level=1)
    doc.add_paragraph("Full reference with example requests/responses: docs/api/m07-patient-portal.md")
    add_table(
        doc, ["Method & path", "Who can call", "Key errors"],
        [
            ["GET /portal/home(+/patients/{id}/home)", "patient", "-"],
            ["GET/POST/PATCH /portal/medicines...", "patient", "403 ask_your_doctor, 409 already_stopped"],
            ["GET /portal/prescribers, /medicine-search, /options", "patient", "-"],
            ["POST /portal/medicine-scans..., GET .../image, .../discard", "patient", "422 invalid_file_type/file_too_large"],
            ["GET /portal/warnings..., POST .../acknowledge", "patient", "404 not_found"],
            ["/portal/reminders, /doses/..., /adherence/week", "patient", "404 not_found"],
            ["/portal/notifications...", "patient", "404 not_found"],
            ["/portal/family...", "patient", "422 cannot_invite_self/already_linked/not_a_dependent"],
        ],
        widths=[9, 4, 7],
    )

    # 8. File walkthrough
    add_heading(doc, "8. Files created/changed", level=1)
    doc.add_paragraph(f"{len(files)} files were created, changed, or deleted for this task (from `git diff --name-only`):")
    add_table(doc, ["File", "What it contains"], [[f, describe_file(f)] for f in files], widths=[11, 7])

    # 9. Testing
    add_heading(doc, "9. Testing", level=1)
    doc.add_paragraph(
        "Tests live under backend/tests/m07_patient_portal/, plus the minimum slices "
        "backend/tests/m04_riskbridge/test_safety_check.py + test_pk_brands.py and "
        "backend/tests/m03_prescription_recognition/test_demo_recognizer.py - all on the "
        "same SAVEPOINT-rollback db_session fixture as every other module's tests."
    )
    add_table(
        doc, ["File", "Covers"],
        [
            ["test_access.py", "own/family-read/dependent-write/removed-link-403/staff-403, portal patient auto-creation"],
            ["test_medicines.py", "CRUD, doctor-prescribed edit/stop protection, brand search incl. typo, prescribers list, options"],
            ["test_scans.py", "type/size/magic-byte checks, Tesseract-missing fallback, discard, confirm creates a medicine"],
            ["test_reminders.py", "scheduler jobs with a fixed clock (idempotent generation, missed after 2h, family notify once), adherence = 2/3 = 67%, full reminder/dose CRUD via the API"],
            ["test_family.py", "invite (generic response, cannot-invite-self), accept/decline, remove, dependent age rule, family home shape"],
            ["test_home.py", "medicine/prescriber-group counts, open-warning summary, unread notifications"],
            ["test_warnings_notifications.py", "list/acknowledge a warning, list/read/read-all notifications"],
            ["m04_riskbridge/test_safety_check.py", "interaction (Brufen+Disprin), resolve on stop, reopen, duplicate ingredient, allergy match, no-warning case"],
            ["m04_riskbridge/test_pk_brands.py", "exact/prefix/typo/generic-name search, limit, unknown brand"],
            ["m03_prescription_recognition/test_demo_recognizer.py", "no Tesseract -> [], exact/fuzzy brand match from OCR text, dedupe + cap at 5"],
        ],
    )
    doc.add_paragraph("Real pytest + coverage output (m07_patient_portal, m04_riskbridge, m03_prescription_recognition):")
    pre = doc.add_paragraph()
    pre_run = pre.add_run(pytest_output.strip()[-5500:])
    pre_run.font.name = "Consolas"
    pre_run.font.size = Pt(7.5)
    doc.add_paragraph("ruff check . :")
    pre2 = doc.add_paragraph()
    pre2_run = pre2.add_run(ruff_output.strip() or "All checks passed!")
    pre2_run.font.name = "Consolas"
    pre2_run.font.size = Pt(8)

    # 10. How to run
    add_heading(doc, "10. How to run it (Windows)", level=1)
    for line in [
        "docker compose up -d db",
        "cd backend && .venv\\Scripts\\activate",
        "pip install -r requirements/base.txt -r requirements/dev.txt",
        "alembic upgrade head",
        "python scripts/seed_auth.py",
        "python scripts/seed_clinical.py",
        "python scripts/seed_portal.py",
        "uvicorn app.main:app --reload",
        "pytest --cov=app/modules/m07_patient_portal",
    ]:
        doc.add_paragraph(line, style="List Bullet")
    doc.add_paragraph(
        "seed_portal.py creates Ayesha Khan (5 medicines, reminders, a week of dose history "
        "at 91% / 30 of 33) plus her family: Rashid Khan (father, own account) and Hira "
        "Khan (9, dependent)."
    )

    # 11. Limitations
    add_heading(doc, "11. Limitations and future work", level=1)
    for line in [
        "LocalInteractionProvider covers 12 hand-picked pairs - Module 4's real DDInter "
        "provider is needed for anything beyond the demo set.",
        "pk_brand_map.csv (~40 brands) is a demo list that needs verification against the "
        "DRAP (Drug Regulatory Authority of Pakistan) register before clinical use.",
        "The demo recognizer has no OCR available in this dev environment (Tesseract is not "
        "installed) - every real upload currently falls back to needs_manual_entry; Module "
        "3's real CNN/OCR recognizer replaces it behind the same Recognizer protocol.",
        "Scanned images are served from local disk (UPLOADS_DIR) - production should move "
        "this to object storage with signed URLs.",
        "The scheduler runs in-process (APScheduler) - a multi-worker production deployment "
        "would need a real distributed scheduler instead.",
        "Family notifications only cover dose-due/missed/new-warning; a richer "
        "notification-preferences screen is future work.",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    # 12. Viva questions
    add_heading(doc, "12. Viva questions and short answers", level=1)
    qa = [
        ("Why does almost every endpoint in this module exist at two paths instead of one with a required patient_id?",
         "So a patient's own portal use (the common case) never has to pass their own id, while a family member acting on "
         "someone else's record still goes through the exact same handler and access check - resolve_portal_patient() is "
         "the one place that decides which patient a call is about."),
        ("Walk through what happens, end to end, when a patient adds Disprin to a list that already has Brufen on it.",
         "POST /portal/medicines creates the Medication row, then calls recheck_patient_medicines(): it finds the "
         "ibuprofen+aspirin pair in interactions_demo.csv, opens a major MedicationWarning, flushes, recomputes both "
         "medicines' current_safety to unsafe, creates a warning_new Notification for the patient, and publishes "
         "\"medications.changed\"."),
        ("Why can a family member read but never edit a real patient's medicines, while they can edit a dependent's?",
         "A real account's medicines are that person's own medical decisions - a helper should see them but never change "
         "them unasked. A dependent has no account of their own, so if the parent who added them couldn't edit, nobody "
         "could."),
        ("What's stored for a family invite token, and why not the plaintext?",
         "Only invite_token_hash - the same pattern as Module 9's password-reset tokens. The plaintext is emailed once "
         "and placed in the Notification's data for the in-app Accept button; storing it in the database would let "
         "anyone who can read that table accept invites they weren't sent."),
        ("Why was RxNav replaced, and what interface lets Module 4 swap in a real provider later without touching this module?",
         "NLM switched off RxNav's interaction API on 2 January 2024. InteractionProvider is a one-method Protocol "
         "(check_pair) that LocalInteractionProvider implements today and a future DDInterProvider will implement "
         "identically - recheck_patient_medicines only calls that one method."),
        ("Why does adherence_week exclude a dose that's due later today, even though its status is still due?",
         "A dose that hasn't happened yet isn't a missed dose - counting it against the patient before its time has "
         "even passed would understate their adherence for no reason."),
        ("What bug did the test suite catch in recheck_patient_medicines, and why did it only show up under this app's session configuration?",
         "current_safety was recomputed from a query that ran before the warnings just written in the same call were "
         "flushed. The app's sessions are autoflush=False, so a brand-new major warning didn't appear to that query "
         "yet - a medicine could end up marked safe right after a major warning opened on it. Fixed with one explicit "
         "db.flush()."),
        ("Why is the uploaded scan's file saved under a random UUID name instead of the original filename?",
         "The original filename is attacker-controlled input - saving it directly risks path traversal or collisions; "
         "a random name plus a validated extension (checked from the image's real content, not its name) is safe by "
         "construction."),
        ("How does the system give a when-needed medicine a row on the reminders screen even though it has no Reminder record?",
         "list_reminders() adds a synthetic row (id=null, is_prn=true, \"taken only when needed\") for any active "
         "when_needed medicine with no Reminder of its own, so Figma 14 has something to render without a fake "
         "database row backing it."),
        ("Why does invite_family_member always return the same message instead of telling the caller whether a match was found?",
         "Otherwise the endpoint becomes an account-enumeration oracle: an attacker could try contacts one at a time "
         "and learn who has a SALUS account from the response alone."),
        ("Why do medications/medicine_scans/reminders belong to Module 4/3/7 rather than being Module 7's own tables outright?",
         "They are the minimum slice of Module 4's medicine-safety domain and Module 3's recognition domain that the "
         "portal needs to exist at all; each is built behind the interface (InteractionProvider, Recognizer) its own "
         "module will extend, so ownership stays correct even though Module 7 implemented the first version."),
        ("Why merge the old ReminderLog and DoseLog into one scheduled_doses table?",
         "A scheduled dose and a logged dose are the same fact (a dose, a time, an outcome) looked at from two "
         "directions - one table with a nullable reminder_id and a status enum represents both without duplicating "
         "columns or needing a join to answer \"what happened to this dose\"."),
    ]
    for q, a in qa:
        p = doc.add_paragraph()
        p.add_run(q).bold = True
        doc.add_paragraph(a)

    doc.add_paragraph()
    disclaimer = doc.add_paragraph()
    disclaimer.add_run(
        "This report contains no real secrets: database passwords and JWT_SECRET are never "
        "printed here - see backend/.env.example for variable names only."
    ).italic = True

    out_path = REPORTS_DIR / "SALUS_Module07_Patient_Portal.docx"
    doc.save(out_path)
    return out_path


if __name__ == "__main__":
    path = build()
    print(f"\nWrote {path}")
