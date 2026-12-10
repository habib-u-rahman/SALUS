"""Generates docs/reports/SALUS_Module09_Authentication.docx: the Word
report for Module 9 (backend) - title page, screen-to-endpoint mapping,
database design with an ER diagram, flow diagrams, security rationale,
API reference, file walkthrough (from git diff), real pytest/coverage
output, run instructions, limitations, and viva questions.

Run from backend/, with the venv active and after the test suite has
been run at least once:
    python scripts/docs/build_module09_report.py

Belongs to: Module 9 Login & Role-Based Access (report tooling only -
never imported by the running app).
"""

import subprocess
import sys
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = BACKEND_DIR.parent
DOCS_DIR = REPO_ROOT / "docs"
REPORTS_DIR = DOCS_DIR / "reports"
DIAGRAMS_DIR = DOCS_DIR / "diagrams" / "module09"

NAVY = RGBColor(0x0B, 0x21, 0x40)
NAVY_HEX = "0B2140"
LIGHT_GREY = "F2F4F7"
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

TEAM = ["Habib Ur Rahman", "Alishba Khalid", "Zehra Nisar"]
SUPERVISOR = "Mr. Muhammad Azher"


# ---------------------------------------------------------------------------
# Shell helpers
# ---------------------------------------------------------------------------


def run(cmd: list[str], cwd: Path = BACKEND_DIR) -> str:
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return (result.stdout or "") + (result.stderr or "")


def changed_files() -> list[str]:
    tracked = run(["git", "diff", "--name-only", "HEAD"], cwd=REPO_ROOT).splitlines()
    untracked = run(
        ["git", "ls-files", "--others", "--exclude-standard"], cwd=REPO_ROOT
    ).splitlines()
    files = sorted({f.strip() for f in (tracked + untracked) if f.strip()})
    return files


def describe_file(path: str) -> str:
    """A short, pattern-based "what this file contains" for the file
    walkthrough table - specific overrides first, then a sensible
    fallback by folder/filename convention."""
    overrides = {
        "backend/app/db/base.py": "TimestampMixin switched to a UUID primary key + timestamps.",
        "backend/app/db/models_registry.py": "Registers every Module 9/10 model (+ Ward) onto Base.metadata.",
        "backend/app/api/deps.py": "Real get_current_user/get_current_active_user (JWT decode + status check).",
        "backend/app/core/config.py": "Adds ADMIN_EMAIL/ADMIN_PASSWORD/DEMO_PASSWORD + rate-limit settings.",
        "backend/app/core/errors.py": "AppError + exception handlers giving every error the same JSON shape.",
        "backend/app/main.py": "Registers the new error handlers.",
        "backend/scripts/seed_auth.py": "Seeds wards, the first admin, and (with --demo) sample accounts.",
        "backend/scripts/docs/build_module09_report.py": "This report generator.",
        "backend/tests/conftest.py": "Transaction-rollback DB fixture + TestClient + email outbox fixture.",
        "backend/tests/helpers.py": "Shared registration payload builders and outbox helpers for tests.",
        "docs/api/module09_auth.md": "Endpoint reference for every Module 9/10 route in this task.",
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
    if "/templates/" in path:
        return "HTML email template."
    if path.startswith("backend/tests/"):
        return "Automated tests."
    if path.endswith("security.py"):
        return "Password hashing, JWT, and token-hashing helpers."
    if path.endswith("permissions.py"):
        return "Role/permission checks (require_role, require_permission)."
    if path.endswith("rate_limit.py"):
        return "In-memory cooldown/hourly-cap limiter."
    if "migrations/versions" in path:
        return "Alembic migration for every new table."
    return "Changed as part of this task."


# ---------------------------------------------------------------------------
# Diagrams
# ---------------------------------------------------------------------------


def _box(ax, xy, w, h, text, fc="white", ec=NAVY_HEX, fontsize=9, fontweight="normal"):
    x, y = xy
    rect = mpatches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02", linewidth=1.4,
        edgecolor=f"#{ec}", facecolor=fc,
    )
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize, fontweight=fontweight, wrap=True)
    return (x, y, w, h)


def _arrow(ax, start, end, label=None, rad=0.0):
    ax.annotate(
        "", xy=end, xytext=start,
        arrowprops={
            "arrowstyle": "-|>", "color": f"#{NAVY_HEX}", "lw": 1.3,
            "connectionstyle": f"arc3,rad={rad}",
        },
    )
    if label:
        mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        ax.text(mx, my + 0.12, label, ha="center", fontsize=7.5, color=f"#{NAVY_HEX}")


def draw_er_diagram(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(13, 9))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 10)
    ax.axis("off")

    # A 3x3 grid: row 1 holds the two parent tables (wards, users) every
    # other table's FK points at; rows 2-3 hold the child tables, one per
    # column so most edges are a single straight vertical/diagonal line.
    boxes = {
        "wards": (0.6, 8.2, 2.4, 1.0),
        "users": (5.3, 8.2, 2.4, 1.0),
        "patient_profiles": (10.0, 8.2, 2.4, 1.0),
        "email_codes": (0.6, 5.6, 2.4, 1.0),
        "staff_profiles": (5.3, 5.6, 2.4, 1.1),
        "audit_logs": (10.0, 5.6, 2.4, 1.0),
        "password_reset_tokens": (0.6, 3.0, 2.6, 1.0),
        "refresh_tokens": (5.3, 3.0, 2.4, 1.0),
        "settings": (10.0, 3.0, 2.4, 1.0),
    }
    positions = {}
    for name, (x, y, w, h) in boxes.items():
        _box(ax, (x, y), w, h, name, fontweight="bold")
        positions[name] = (x, y, w, h)

    def anchor(name, side, frac=0.5):
        x, y, w, h = positions[name]
        return {
            "top": (x + w * frac, y + h),
            "bottom": (x + w * frac, y),
            "left": (x, y + h * frac),
            "right": (x + w, y + h * frac),
        }[side]

    # Every edge is a REAL foreign key pointing straight at its parent
    # table (users or wards). Only refresh_tokens -> users is curved
    # (rad) purely to route around the staff_profiles box sitting
    # directly between them in the same column - it still ends at users.
    # Labels sit 25% of the way from the CHILD end, where lines are
    # spatially separated, instead of at the midpoint where many of them
    # would otherwise overlap near the shared "users" target.
    # (start, end, label, curve radius, label (t-along-line, dx, dy))
    edges = [
        (anchor("patient_profiles", "left"), anchor("users", "right"), "user_id", 0.0, (0.28, 0, 0)),
        (anchor("staff_profiles", "top"), anchor("users", "bottom"), "user_id", 0.0, (0.28, 0, 0)),
        (anchor("staff_profiles", "left", 0.75), anchor("wards", "right", 0.3), "ward_id", 0.0, (0.28, 0, 0)),
        (anchor("email_codes", "top", 0.7), anchor("users", "bottom", 0.15), "user_id", 0.0, (0.28, 0, 0)),
        (anchor("audit_logs", "top", 0.3), anchor("users", "bottom", 0.85), "actor_user_id\n(nullable)", 0.0, (0.28, 0, 0)),
        (anchor("password_reset_tokens", "top", 0.6), anchor("users", "bottom", 0.65), "user_id", 0.0, (0.28, 0, 0)),
        # Bowed right around the staff_profiles box in between - label pushed
        # further right (bigger dx) so it clears both the curve and that box.
        (anchor("refresh_tokens", "top", 0.5), anchor("users", "bottom", 0.5), "user_id", 0.45, (0.5, 1.4, 0)),
        (anchor("settings", "top", 0.3), anchor("users", "bottom", 0.95), "updated_by\n(nullable)", 0.0, (0.28, 0, 0)),
    ]
    for start, end, label, rad, (t, dx, dy) in edges:
        _arrow(ax, start, end, rad=rad)
        lx, ly = start[0] + (end[0] - start[0]) * t + dx, start[1] + (end[1] - start[1]) * t + dy
        ax.text(lx, ly, label, ha="center", va="center", fontsize=7, color=f"#{NAVY_HEX}",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5})

    ax.set_title(
        "Module 9/10 database - every arrow is a foreign key pointing at its parent table",
        fontsize=11, color=f"#{NAVY_HEX}",
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def draw_flow_diagram(steps: list[str], title: str, out_path: Path) -> None:
    n = len(steps)
    cols = min(n, 3)
    rows = (n + cols - 1) // cols
    fig, ax = plt.subplots(figsize=(10, 1.9 * rows + 0.6))
    ax.set_xlim(0, cols * 3.4)
    ax.set_ylim(0, rows * 1.9 + 0.3)
    ax.axis("off")
    ax.set_title(title, fontsize=11, color=f"#{NAVY_HEX}", fontweight="bold")

    box_w, box_h = 2.9, 1.1
    coords = []
    for i, step in enumerate(steps):
        row = i // cols
        col = i % cols
        x = col * 3.4 + 0.2
        y = rows * 1.9 - row * 1.9 - box_h
        _box(ax, (x, y), box_w, box_h, step, fontsize=8.5)
        coords.append((x, y, box_w, box_h, row, col))

    for i in range(len(coords) - 1):
        x1, y1, w1, h1, r1, c1 = coords[i]
        x2, y2, w2, h2, r2, c2 = coords[i + 1]
        if r1 == r2:
            _arrow(ax, (x1 + w1, y1 + h1 / 2), (x2, y2 + h2 / 2))
        else:
            _arrow(ax, (x1 + w1 / 2, y1), (x1 + w1 / 2, y1 - 0.35))
            _arrow(ax, (x1 + w1 / 2, y1 - 0.35), (x2 + w2 / 2, y2 + h2))

    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


FLOWS = {
    "registration": (
        "Registration",
        ["Fill role-specific form", "POST /auth/register", "Create user\n(pending_verification)",
         "Generate 6-digit code\n(store only its hash)", "Email the code (dev: console)",
         "201 + next=verify_email"],
    ),
    "email_verification": (
        "Email verification",
        ["Enter 6-digit code", "POST /auth/verify-email", "Code valid & not expired?",
         "Patient: status=active\n+ auto sign-in", "Doctor/Nurse: status=pending_approval\n+ run automatic checks"],
    ),
    "staff_approval": (
        "Staff approval (admin)",
        ["Admin opens\nAccount requests", "Reviews automatic checks\n+ permissions preview",
         "Approve / Reject /\nAsk for more info", "User notified by email",
         "Approved -> can sign in"],
    ),
    "sign_in": (
        "Sign in",
        ["POST /auth/login", "Locked out?\n(5 wrong attempts)", "Verify password",
         "Check account status", "Issue access + refresh tokens"],
    ),
    "refresh_rotation": (
        "Refresh token rotation",
        ["POST /auth/refresh", "Old refresh token\nrevoked", "New access + refresh\npair issued",
         "Old token reused?\n-> revoke ALL sessions"],
    ),
    "password_reset": (
        "Forgot / reset password",
        ["POST /auth/forgot-password", "Email reset link\n(30 min, single use)",
         "POST /auth/reset-password", "Password updated,\nall sessions revoked"],
    ),
    "role_checks": (
        "Server-side role checks",
        ["Request hits a route", "get_current_active_user\ndecodes the JWT",
         "require_role /\nrequire_permission", "403 forbidden,\nor the request proceeds"],
    ),
}


# ---------------------------------------------------------------------------
# docx helpers
# ---------------------------------------------------------------------------


def shade_cell(cell, hex_color: str) -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    cell._tc.get_or_add_tcPr().append(shd)


def set_cell_text(cell, text: str, bold: bool = False, color: RGBColor | None = None, size: int = 10) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color


def add_heading(doc: Document, text: str, level: int = 1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = NAVY
    return h


def add_table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float] | None = None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        set_cell_text(cell, header, bold=True, color=WHITE)
        shade_cell(cell, NAVY_HEX)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], str(value), size=9)
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    return table


def add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._r.append(fld)


def add_toc_field(doc: Document) -> None:
    paragraph = doc.add_paragraph()
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = 'TOC \\o "1-2" \\h \\z \\u'
    fld_char_sep = OxmlElement("w:fldChar")
    fld_char_sep.set(qn("w:fldCharType"), "separate")
    fld_char_text = OxmlElement("w:t")
    fld_char_text.text = "Right-click and choose 'Update Field' to build the table of contents."
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    r_element = run._r
    r_element.append(fld_char_begin)
    r_element.append(instr_text)
    r_element.append(fld_char_sep)
    r_element.append(fld_char_text)
    r_element.append(fld_char_end)


def set_base_style(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21.0)  # A4
    footer_paragraph = section.footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number_field(footer_paragraph)


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def build() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)

    print("Drawing ER diagram...")
    er_path = DIAGRAMS_DIR / "er_diagram.png"
    draw_er_diagram(er_path)

    flow_paths = {}
    for key, (title, steps) in FLOWS.items():
        print(f"Drawing flow diagram: {title}")
        path = DIAGRAMS_DIR / f"flow_{key}.png"
        draw_flow_diagram(steps, title, path)
        flow_paths[key] = path

    print("Running pytest with coverage (this runs the real suite)...")
    pytest_output = run(
        [
            sys.executable, "-m", "pytest",
            "--cov=app/modules/m09_auth_rbac", "--cov=app/modules/m10_admin",
            "--cov-report=term-missing", "-q",
        ]
    )
    ruff_output = run([sys.executable, "-m", "ruff", "check", "."])

    files = changed_files()

    doc = Document()
    set_base_style(doc)

    # 1. Title page
    doc.add_paragraph()
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_ = title_p.add_run("SALUS")
    run_.font.size = Pt(40)
    run_.font.bold = True
    run_.font.color.rgb = NAVY

    subtitle_p = doc.add_paragraph()
    subtitle_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_ = subtitle_p.add_run("Module 9: Login & Role-Based Access (Backend)")
    run_.font.size = Pt(20)
    run_.font.color.rgb = NAVY

    for line in [
        "An AI-Based Patient Safety Platform Using Multiple AI Agents for",
        "Early Sepsis Warning and Continuous Medicine Safety Checking",
        "",
        "University Institute of Information Technology (UIIT)",
        "PMAS-Arid Agriculture University, Rawalpindi",
        "",
        f"Team: {', '.join(TEAM)}",
        f"Supervisor: {SUPERVISOR}",
        f"Date: {date.today().isoformat()}",
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(line)

    doc.add_page_break()

    add_heading(doc, "Table of Contents", level=1)
    add_toc_field(doc)
    doc.add_page_break()

    # 2. Summary
    add_heading(doc, "1. Summary", level=1)
    doc.add_paragraph(
        "Module 9 is the front door of SALUS: it decides who is allowed into the "
        "system and what they can do once inside. Every patient, doctor, nurse, "
        "and administrator signs in through this module, and every other module's "
        "routes depend on it to know the caller's identity and role before doing "
        "anything with patient data."
    )
    doc.add_paragraph(
        "Patient safety depends on this module in two concrete ways. First, a "
        "nurse must never be able to approve a treatment plan, and a patient must "
        "never see another patient's record - Module 9 enforces this on the "
        "server, not just by hiding buttons in the UI, so a modified or scripted "
        "request is rejected the same way a normal one would be. Second, doctor "
        "and nurse accounts are not trusted on registration alone: an "
        "administrator reviews their PMDC/Staff ID and other automatic checks "
        "before the account can touch any clinical data, which is what stops an "
        "unverified person from appearing in the system as a clinician."
    )
    doc.add_paragraph(
        "This report covers the backend implementation only: database design, "
        "every endpoint, the security decisions behind them, and the automated "
        "test suite that proves the flows above actually behave as described."
    )

    # 3. Figma -> backend mapping
    add_heading(doc, "2. Figma screen -> backend mapping", level=1)
    add_table(
        doc,
        ["Figma screen", "Endpoint(s)"],
        [
            ["01 Sign in", "POST /auth/login, POST /auth/token"],
            ["02-04 Create account", "GET /auth/options, POST /auth/register"],
            ["05 Verify email", "POST /auth/verify-email, POST /auth/resend-code"],
            ["06 Account under review", "(informational - see login's account_under_review error)"],
            ["07 Forgot password", "POST /auth/forgot-password"],
            ["08 Set a new password", "GET /auth/reset-password/validate, POST /auth/reset-password"],
            ["32 Account requests", "GET /admin/account-requests, GET .../recent-decisions"],
            ["33 Review account", "GET/PATCH /admin/account-requests/{id}, approve/reject/request-info"],
        ],
    )

    # 4. Database design
    add_heading(doc, "3. Database design", level=1)
    doc.add_paragraph(
        "Every table below inherits TimestampMixin (id: UUID primary key, "
        "created_at, updated_at). Foreign keys point at users.id except where noted."
    )
    doc.add_picture(str(er_path), width=Cm(17))
    db_tables = [
        ("users", [
            ("full_name, email, mobile_number", "unique email/mobile", "identity + contact"),
            ("password_hash", "bcrypt, cost 12", "never store plaintext"),
            ("role, status", "enums", "patient/doctor/nurse/admin; 6 account states"),
            ("failed_login_count, locked_until", "int, timestamp", "brute-force lockout"),
            ("password_changed_at", "timestamp", "invalidates older access tokens"),
        ]),
        ("patient_profiles", [("user_id", "unique FK", "1:1 with users"), ("date_of_birth, gender", "date, enum", "registration fields")]),
        ("staff_profiles", [
            ("user_id", "unique FK", "1:1 with users"),
            ("licence_type, licence_number", "enum, unique", "PMDC or Staff ID"),
            ("ward_id", "FK -> wards", "doctor Department / nurse Ward"),
            ("checks", "JSONB", "automatic-checks snapshot for the admin screen"),
            ("reviewed_by, reviewed_at, review_note, rejection_reason, info_request_message", "-", "admin decision trail"),
        ]),
        ("email_codes", [("user_id", "FK", "who it's for"), ("code_hash, expires_at, attempts, used_at", "-", "6-digit code, hashed")]),
        ("password_reset_tokens", [("user_id", "FK", "who it's for"), ("token_hash, expires_at, used_at", "-", "single-use reset link")]),
        ("refresh_tokens", [("user_id", "FK", "who it's for"), ("token_hash, expires_at, revoked_at, replaced_by_id", "-", "rotation chain + revocation")]),
        ("wards", [("name, code, kind", "unique name", "doctor Department / nurse Ward options")]),
        ("audit_logs", [("actor_user_id, actor_type", "nullable FK", "who did it (or system/agent)"), ("action, entity, entity_id, details", "-", "what happened")]),
        ("settings", [("key, value", "unique key, JSONB", "admin-tunable values (e.g. hospital_email_domains)")]),
    ]
    for table_name, rows in db_tables:
        doc.add_paragraph()
        p = doc.add_paragraph()
        p.add_run(table_name).bold = True
        add_table(doc, ["Column(s)", "Type/rule", "Why"], rows)

    # 5. Flows
    add_heading(doc, "4. How each flow works", level=1)
    flow_text = {
        "registration": "The role-specific form posts to /auth/register. The backend checks email/mobile/licence "
                        "uniqueness, validates every field (Part C rules), creates the user as pending_verification, "
                        "and emails a 6-digit code - only its hash is ever stored.",
        "email_verification": "The user enters the code. A patient is activated immediately and signed in automatically "
                               "(the same tokens a login would return). A doctor/nurse moves to pending_approval and the "
                               "automatic checks (email verified, licence format, hospital email domain, no duplicate) "
                               "are computed and stored for the admin screen.",
        "staff_approval": "An administrator opens Account requests (Figma 32), reviews a request (33) - the automatic "
                           "checks, the role's permissions, and can correct any field - then approves, rejects (with a "
                           "reason), or asks for more information. The user is emailed and sees the outcome the next "
                           "time they try to sign in.",
        "sign_in": "Login checks the account lockout first, then the password, then the account status. Five wrong "
                   "passwords lock the account for 15 minutes; a correct password resets that counter. Only an active "
                   "account receives tokens - every other status returns a specific 403 (or 423 while locked) instead.",
        "refresh_rotation": "Each refresh returns a new access+refresh pair and revokes the one just used. If an "
                             "already-revoked token is presented again, every refresh token for that user is revoked - "
                             "treating reuse of a dead token as a sign the old token leaked.",
        "password_reset": "Forgot-password always returns the same generic message (no account enumeration) and, for "
                           "a real account, emails a single-use link valid for 30 minutes. Resetting requires the new "
                           "password to differ from the current one and revokes every existing session.",
        "role_checks": "Every protected route depends on get_current_active_user (valid, non-expired, active-account "
                       "token) and then require_role/require_permission, which is also where the admin screen's "
                       "\"What this account can do\" list comes from (the same ROLE_PERMISSIONS table).",
    }
    for key, (title, _) in FLOWS.items():
        add_heading(doc, title, level=2)
        doc.add_paragraph(flow_text[key])
        doc.add_picture(str(flow_paths[key]), width=Cm(16))

    # 6. Security decisions
    add_heading(doc, "5. Security decisions and why", level=1)
    add_table(
        doc,
        ["Decision", "Why"],
        [
            ["bcrypt (cost 12) for passwords", "Slow, salted hashing designed to resist offline brute-force."],
            ["Codes/tokens stored only as SHA-256 hashes", "A database leak alone cannot be used to sign in or verify."],
            ["Short-lived JWT access token (15 min) + rotated refresh token", "Limits how long a stolen access token is useful; refresh rotation detects reuse."],
            ["Refresh-token reuse revokes every session", "Treats a replayed, already-rotated token as evidence of theft."],
            ["5 wrong passwords -> 15 minute lockout", "Slows credential-stuffing/brute-force without permanently locking out a user."],
            ["No account enumeration on resend-code/forgot-password", "Always the same response, whether or not the email exists."],
            ["Server-side role checks (require_role/require_permission)", "A hidden button is not access control; every route checks the role itself."],
            ["Audit log on every security-relevant action", "admin.account_approved/rejected, auth.login_failed/success, etc. - reviewable, not just logged to a file."],
            ["Secrets only in .env, never in code/docs/this report", "JWT_SECRET, DB password, admin password are never hard-coded or printed."],
        ],
    )

    # 7. API reference
    add_heading(doc, "6. API reference", level=1)
    doc.add_paragraph("Full endpoint reference with example requests/responses: docs/api/module09_auth.md "
                       "(also available live at /docs and /redoc on the running backend).")
    add_table(
        doc,
        ["Method & path", "Who can call", "Key errors"],
        [
            ["GET /auth/options", "anyone", "-"],
            ["POST /auth/register", "anyone", "422 validation_error, 409 email/mobile/licence_taken"],
            ["POST /auth/verify-email", "anyone", "400 invalid_code, 400 code_locked"],
            ["POST /auth/resend-code", "anyone", "429 resend_too_soon, 429 rate_limited"],
            ["POST /auth/login", "anyone", "401 invalid_credentials, 423 account_locked, 403 (5 status variants)"],
            ["POST /auth/refresh", "refresh token holder", "401 invalid_refresh_token"],
            ["POST /auth/logout, /logout-all", "refresh token / signed-in user", "-"],
            ["POST /auth/forgot-password", "anyone", "429 rate_limited"],
            ["GET /auth/reset-password/validate", "anyone", "400 invalid_or_expired"],
            ["POST /auth/reset-password", "anyone", "400 invalid_or_expired, 400 same_as_old"],
            ["GET/PATCH /users/me, POST .../change-password", "signed-in user", "409 mobile_taken, 401 invalid_credentials"],
            ["GET /admin/account-requests(/recent-decisions)", "admin", "-"],
            ["GET/PATCH /admin/account-requests/{id}", "admin", "404 not_found, 409 *_taken"],
            [".../approve, /reject, /request-info", "admin", "404 not_found, 422 invalid_role/ward"],
            ["GET/PATCH /admin/users(/{id})", "admin", "400 cannot_modify_self, 404 not_found"],
        ],
        widths=[7, 4, 7],
    )

    # 8. File walkthrough
    add_heading(doc, "7. Folder and file walkthrough", level=1)
    doc.add_paragraph(f"{len(files)} files were created or changed for this task (from `git diff --name-only`):")
    add_table(doc, ["File", "What it contains"], [[f, describe_file(f)] for f in files], widths=[11, 7])

    # 9. Testing
    add_heading(doc, "8. Testing", level=1)
    doc.add_paragraph(
        "Tests live under backend/tests/m09_auth_rbac/ and backend/tests/m10_admin/, mirroring the module "
        "folders. Each test runs inside a SAVEPOINT that is rolled back afterwards (see tests/conftest.py), so "
        "the suite is safe to run against the same database used for development (TEST_DATABASE_URL == "
        "DATABASE_URL here). Emails are captured by an in-memory outbox fixture instead of actually being sent."
    )
    add_table(
        doc,
        ["File", "Covers"],
        [
            ["test_auth.py", "register (all 3 roles + every validation rule), verify-email, resend-code, login "
                             "(all statuses + lockout), refresh rotation + reuse detection, logout(-all), "
                             "forgot/reset password, /users/me"],
            ["test_permissions.py", "no-token rejection, cross-role 403s, suspended-account token rejection, "
                                    "ROLE_PERMISSIONS matrix, require_permission"],
            ["test_email_service.py", "dev-console fallback, real SMTP path, every template renders its data"],
            ["m10_admin/test_admin.py", "account-request list/counts/search, approve/reject/request-info + "
                                        "emails + audit rows, admin user list/update, self-suspend guard"],
            ["m10_admin/test_settings_service.py", "Setting get/set round-trip and defaults"],
        ],
    )
    doc.add_paragraph("Real pytest + coverage output (app/modules/m09_auth_rbac and app/modules/m10_admin):")
    pre = doc.add_paragraph()
    pre_run = pre.add_run(pytest_output.strip()[-4000:])
    pre_run.font.name = "Consolas"
    pre_run.font.size = Pt(8)
    doc.add_paragraph("ruff check . :")
    pre2 = doc.add_paragraph()
    pre2_run = pre2.add_run(ruff_output.strip() or "All checks passed!")
    pre2_run.font.name = "Consolas"
    pre2_run.font.size = Pt(8)

    # 10. How to run
    add_heading(doc, "9. How to run it (Windows)", level=1)
    doc.add_paragraph("Environment variables (names only - see backend/.env.example for the full list, never real values):")
    add_table(
        doc,
        ["Variable", "Purpose"],
        [
            ["DATABASE_URL / TEST_DATABASE_URL", "PostgreSQL connection string"],
            ["JWT_SECRET, JWT_ALGORITHM", "access-token signing"],
            ["ACCESS_TOKEN_MINUTES, REFRESH_TOKEN_DAYS, REFRESH_TOKEN_REMEMBER_ME_DAYS", "token lifetimes"],
            ["EMAIL_CODE_MINUTES, EMAIL_CODE_MAX_ATTEMPTS", "verification-code rules"],
            ["LOGIN_MAX_FAILED_ATTEMPTS, LOGIN_LOCKOUT_MINUTES", "login lockout"],
            ["RESEND_CODE_COOLDOWN_SECONDS, RESEND_CODE_MAX_PER_HOUR, FORGOT_PASSWORD_MAX_PER_HOUR", "rate limits"],
            ["ADMIN_EMAIL, ADMIN_PASSWORD, DEMO_PASSWORD", "seed_auth.py"],
            ["SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM", "outbound email (blank = log to console)"],
        ],
    )
    for line in [
        "docker compose up -d db",
        "cd backend && .venv\\Scripts\\activate",
        "pip install -r requirements/base.txt -r requirements/dev.txt",
        "copy .env.example .env   (then fill in real values)",
        "alembic upgrade head",
        "python scripts/seed_auth.py --demo",
        "uvicorn app.main:app --reload",
        "pytest --cov=app/modules/m09_auth_rbac --cov=app/modules/m10_admin",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    # 11. Limitations
    add_heading(doc, "10. Limitations and future work", level=1)
    for line in [
        "No real PMDC/PNC registry lookup - licence_format only checks the number's shape; the admin confirms it manually.",
        "\"Ask for more info\" has no in-app reply form - the user replies by email (see docs/api/module09_auth.md).",
        "No SMS OTP - email is the only verification channel.",
        "No 2FA for admin accounts.",
        "In-memory rate limiting is per-process - fine for this single-instance academic deployment, not for a multi-worker production one.",
        "Frontend wiring (actually calling these endpoints from the React screens) is a separate task.",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    # 12. Viva questions
    add_heading(doc, "11. Viva questions and short answers", level=1)
    qa = [
        ("Why hash both passwords and verification codes/tokens, not just passwords?",
         "A leaked codes/tokens table would otherwise let an attacker verify emails or reset passwords directly; "
         "hashing means the leak alone is useless."),
        ("Why a short-lived access token plus a separate refresh token instead of one long-lived token?",
         "A stolen access token only works for 15 minutes; the refresh token can be revoked server-side, which a "
         "self-contained JWT alone cannot be."),
        ("What stops a stolen refresh token from being used forever?",
         "Rotation: every refresh issues a new token and revokes the old one. If the old (dead) token is ever "
         "presented again, that is treated as reuse and every session for that user is revoked."),
        ("Why does the server check roles again if the frontend already hides doctor-only buttons?",
         "Hiding a button is a UI convenience, not security - a modified request or a different client can call "
         "the API directly, so every route must check the role itself."),
        ("Why do doctor/nurse accounts need admin approval but patients don't?",
         "A patient account only grants access to that patient's own data. A doctor/nurse account grants access "
         "to other people's clinical data, so its licence/registration needs a human check first."),
        ("What are the four automatic checks, and which one is purely automatic vs partly manual?",
         "email_verified, licence_format, hospital_email_domain, no_duplicate. licence_format only checks the "
         "shape of the number (e.g. 5120-PK) - there's no real PMDC registry API, so the admin still confirms it "
         "manually before approving."),
        ("Why is the same error message used for 'wrong email' and 'wrong password'?",
         "To avoid confirming whether an email address has an account at all (account enumeration)."),
        ("Why lock the account for 15 minutes after 5 wrong passwords instead of banning the IP?",
         "Per-account lockout stops brute-forcing one specific account regardless of which IP the attacker uses; "
         "it also can't be used to lock an unrelated user out by spoofing their IP."),
        ("Why is the TimestampMixin id a UUID rather than an auto-incrementing integer?",
         "A UUID can't be enumerated (guessing /users/1, /users/2, ...) and can be generated before the row is "
         "even inserted."),
        ("Why keep registration data (patient_profiles) separate from the future clinical Patient record in Module 8?",
         "Login/account data and clinical data have different owners and lifecycles - Module 8 can redesign its "
         "Patient table later without touching authentication."),
        ("How does the admin's 'What this account can do' list stay in sync with the actual permission checks?",
         "Both read from the same ROLE_PERMISSIONS dictionary in permissions.py - there is only one source of truth."),
        ("What happens to a user's other sessions when they change or reset their password?",
         "Every refresh token for that user is revoked, so every other signed-in device/browser is forced to "
         "sign in again."),
    ]
    for q, a in qa:
        p = doc.add_paragraph()
        p.add_run(q).bold = True
        doc.add_paragraph(a)

    doc.add_paragraph()
    disclaimer = doc.add_paragraph()
    disclaimer.add_run(
        "This report contains no real secrets: database passwords, JWT_SECRET, and admin/demo passwords are "
        "never printed here - see backend/.env.example for variable names only."
    ).italic = True

    out_path = REPORTS_DIR / "SALUS_Module09_Authentication.docx"
    doc.save(out_path)
    return out_path


if __name__ == "__main__":
    path = build()
    print(f"\nWrote {path}")
