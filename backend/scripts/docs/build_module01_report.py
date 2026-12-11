"""Generates docs/reports/SALUS_Module01_Data_Intake.docx: the Word
report for Module 1 (backend) - title page, Figma screen mapping,
database design with an ER diagram, data-flow diagram, the measurement
catalogue, validation + NEWS2 (with the Ali Raza worked example), FHIR
explained simply, the generator (with a line chart of its own output),
API reference, file walkthrough (from git diff), real pytest/coverage
output, run instructions, limitations, and viva questions.

Run from backend/, with the venv active and after the test suite has
been run at least once:
    python scripts/docs/build_module01_report.py

Belongs to: Module 1 Data Intake (report tooling only - never imported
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

from app.modules.m01_data_intake.fhir import loinc_codes  # noqa: E402
from app.modules.m01_data_intake.generator.scenarios import SCENARIOS  # noqa: E402
from app.modules.m01_data_intake.models.enums import Consciousness  # noqa: E402
from app.modules.m01_data_intake.services.news2 import compute_news2  # noqa: E402

DIAGRAMS_DIR = DOCS_DIR / "diagrams" / "module01"


# ---------------------------------------------------------------------------
# Diagrams
# ---------------------------------------------------------------------------


def draw_er_diagram(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(13, 8))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 8.5)
    ax.axis("off")

    boxes = {
        "wards\n(existing)": (0.6, 6.6, 2.6, 1.0),
        "users\n(existing)": (5.3, 6.6, 2.6, 1.0),
        "beds": (0.6, 4.4, 2.6, 1.0),
        "patients": (5.3, 4.4, 2.6, 1.0),
        "generator_runs": (10.0, 4.4, 2.6, 1.0),
        "observations": (2.9, 1.8, 2.8, 1.1),
        "patient_allergies": (7.6, 1.8, 2.8, 1.1),
    }
    positions = {}
    for name, (x, y, w, h) in boxes.items():
        box(ax, (x, y), w, h, name, fontweight="bold")
        positions[name] = (x, y, w, h)

    def anchor(name, side, frac=0.5):
        x, y, w, h = positions[name]
        return {
            "top": (x + w * frac, y + h), "bottom": (x + w * frac, y),
            "left": (x, y + h * frac), "right": (x + w, y + h * frac),
        }[side]

    edges = [
        (anchor("beds", "top"), anchor("wards\n(existing)", "bottom", 0.3), "ward_id"),
        (anchor("patients", "top", 0.3), anchor("wards\n(existing)", "bottom", 0.7), "ward_id"),
        (anchor("patients", "top", 0.7), anchor("users\n(existing)", "bottom", 0.3), "attending_doctor_id,\nuser_id (nullable)"),
        (anchor("patients", "right"), anchor("beds", "right"), "bed_id\n(nullable, unique)"),
        (anchor("generator_runs", "left"), anchor("users\n(existing)", "bottom", 0.9), "started_by"),
        (anchor("generator_runs", "bottom"), anchor("patients", "right", 0.2), "patient_id"),
        (anchor("observations", "top", 0.3), anchor("patients", "bottom", 0.2), "patient_id"),
        (anchor("observations", "top", 0.8), anchor("generator_runs", "bottom", 0.2), "generator_run_id\n(nullable)"),
        (anchor("patient_allergies", "top"), anchor("patients", "bottom", 0.8), "patient_id"),
    ]
    for start, end, label in edges:
        arrow(ax, start, end)
        mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        ax.text(mx, my, label, ha="center", va="center", fontsize=7, color=f"#{NAVY_HEX}",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5})

    ax.set_title(
        "Module 1 database - beds/patients are the minimal Module 8 slice Module 1 needed",
        fontsize=11, color=f"#{NAVY_HEX}",
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


DATA_FLOW_STEPS = [
    "Nurse (Figma 20) /\ndevice / generator", "POST /readings,\n/fhir/Observation, or\ngenerator panel",
    "Validate\n(fhir/validators.py)", "Convert to FHIR\n(fhir/converters.py)",
    "Store in PostgreSQL\n(Observation row)", "Publish\n\"observations.recorded\"",
    "Module 2 scores risk /\nModule 8 pushes to the\ndashboard over WebSocket",
]


def draw_ali_raza_chart(out_path: Path) -> None:
    readings = SCENARIOS["ali_raza_sepsis"].generate(seed=1)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)

    for key, color in [("heart_rate", "#c0392b"), ("respiratory_rate", "#1a4fa3"), ("spo2", "#1a8a5f")]:
        points = sorted((r.offset_minutes / 60, r.value) for r in readings if r.key == key)
        ax1.plot([p[0] for p in points], [p[1] for p in points], label=key, color=color, linewidth=1.6)
    ax1.set_ylabel("value")
    ax1.set_title("Ali Raza sepsis scenario - vitals over 8 simulated hours", color=f"#{NAVY_HEX}")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.grid(alpha=0.3)

    egfr = sorted((r.offset_minutes / 60, r.value) for r in readings if r.key == "egfr")
    ax2.plot([p[0] for p in egfr], [p[1] for p in egfr], color="#8a1a4f", linewidth=1.8, marker="o", markersize=3)
    ax2.set_ylabel("eGFR (mL/min/1.73m2)")
    ax2.set_xlabel("simulated hour")
    ax2.set_title("eGFR falling 64 -> 38 (what RiskBridge later reacts to)", color=f"#{NAVY_HEX}")
    ax2.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def describe_file(path: str) -> str:
    overrides = {
        "backend/app/core/events.py": "In-process publish/subscribe used to hand off to Module 2/8.",
        "backend/app/main.py": "Registers the new routers + captures the main event loop for the generator.",
        "backend/app/db/models_registry.py": "Registers Observation/PatientAllergy/GeneratorRun/Patient/Bed.",
        "backend/app/modules/m08_dashboard/models/patient.py": "Real Patient + Bed models (was a TODO stub).",
        "backend/app/modules/m08_dashboard/services/patients.py": "MRN allocation, admit/discharge.",
        "backend/app/modules/m08_dashboard/routes/patients.py": "Admit/list/get/discharge + ward bed lookup.",
        "backend/app/modules/m09_auth_rbac/permissions.py": "Adds require_patient_access.",
        "backend/scripts/seed_clinical.py": "Beds, Ali Raza's admission + 2h pre-loaded history, 3 stable patients.",
        "backend/scripts/docs/report_helpers.py": "Shared report-generator helpers (moved out of the Module 9 script).",
        "backend/scripts/docs/build_module01_report.py": "This report generator.",
        "docs/api/module01_data_intake.md": "Endpoint reference for every Module 1 route in this task.",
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
    if "/fhir/" in path:
        return "FHIR catalogue/validators/converters."
    if "/generator/" in path:
        return "Demo generator (simulator/scenarios/runner)."
    if path.startswith("backend/tests/"):
        return "Automated tests."
    if "migrations/versions" in path:
        return "Alembic migration for every new table."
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

    print("Drawing data-flow diagram...")
    flow_path = DIAGRAMS_DIR / "flow_data_intake.png"
    draw_flow_diagram(DATA_FLOW_STEPS, "How a reading becomes a stored, FHIR-tagged Observation", flow_path)

    print("Drawing Ali Raza scenario chart...")
    chart_path = DIAGRAMS_DIR / "ali_raza_vitals.png"
    draw_ali_raza_chart(chart_path)

    print("Running pytest with coverage (this runs the real suite)...")
    pytest_output = run(
        [sys.executable, "-m", "pytest", "--cov=app/modules/m01_data_intake",
         "--cov-report=term-missing", "-q"]
    )
    ruff_output = run([sys.executable, "-m", "ruff", "check", "."])
    files = changed_files()

    doc = Document()
    set_base_style(doc)
    add_title_page(
        doc, subtitle="Module 1: Data Intake & Demonstration Generator (Backend)",
        date_str=date.today().isoformat(),
    )

    # 1. Summary
    add_heading(doc, "1. Summary", level=1)
    doc.add_paragraph(
        "Module 1 is where every number in SALUS comes from. A nurse recording vitals "
        "(Figma 20), a bedside monitor talking FHIR, and the demo generator all go through "
        "exactly the same path: validate, convert to FHIR, store, and tell the rest of the "
        "system a reading just arrived."
    )
    doc.add_paragraph(
        "Every other module depends on this one. Module 2's LSTM needs a clean, "
        "consistently-coded history to train on and score against; Module 4 RiskBridge and "
        "Module 8's dashboard both react to the 'observations.recorded' event this module "
        "publishes; and the demo generator is what makes the whole system demonstrable "
        "without a real hospital feed - including an 8-hour sepsis case compressed into "
        "2 minutes."
    )
    doc.add_paragraph(
        "This report covers the backend implementation only: database design, every "
        "endpoint, the validation/NEWS2/FHIR logic behind them, the generator, and the "
        "automated test suite that proves it all behaves as described."
    )

    # 2. Figma mapping
    add_heading(doc, "2. Figma screen -> backend mapping", level=1)
    add_table(
        doc, ["Figma screen", "Endpoint(s)"],
        [
            ["20 Record readings", "POST /patients/{id}/readings/check, POST .../readings, GET /wards/{id}/beds"],
            ["21 Patient timeline", "GET /patients/{id}/observations, .../observations/latest, .../vitals-series"],
        ],
    )

    # 3. Database design
    add_heading(doc, "3. Database design", level=1)
    doc.add_paragraph(
        "Every table below inherits TimestampMixin (id: UUID primary key, created_at, "
        "updated_at). beds and patients are the minimum Module 8 slice Module 1 needed - "
        "Module 8 owns the full patient record later."
    )
    doc.add_picture(str(er_path), width=Cm(17))
    db_tables = [
        ("beds", [("ward_id", "FK -> wards", "-"), ("label, is_icu, is_occupied", "unique (ward_id, label)", "e.g. 'Bed 12', 'ICU-3'")]),
        ("patients", [
            ("mrn", "unique, 'SAL-000123'", "allocated from patient_mrn_seq (race-safe under concurrent admissions)"),
            ("sex, status", "enums", "male/female/other; admitted/discharged"),
            ("bed_id", "FK -> beds, nullable, unique", "unique -> at most one admitted patient per bed"),
            ("attending_doctor_id, user_id", "nullable FKs -> users", "doctor assignment; portal account link"),
            ("is_simulated", "bool", "demo generator / Ali Raza-style patients"),
        ]),
        ("observations", [
            ("patient_id, category, code, name", "-", "LOINC code + our short key, e.g. 'heart_rate'"),
            ("value_num, value_text, unit", "nullable", "value_text only for consciousness"),
            ("effective_at, received_at", "-", "when measured vs when it arrived"),
            ("source", "enum", "manual/device/generator/fhir_api/physionet_replay"),
            ("status, error_reason", "enum + text", "final/entered_in_error - never deleted"),
            ("flags, panel_id, fhir_json", "JSONB, UUID, JSONB", "['high'] etc.; groups one Save; the FHIR resource"),
        ]),
        ("patient_allergies", [("substance, rxcui, reaction, severity, status", "-", "FHIR AllergyIntolerance, normalised")]),
        ("generator_runs", [
            ("scenario, speed_factor, interval_minutes, sim_start, seed", "-", "what/how fast/from when"),
            ("status", "enum", "running/finished/stopped/failed"),
            ("source_path", "nullable", "physionet_replay's .psv file path only"),
        ]),
    ]
    for table_name, rows in db_tables:
        doc.add_paragraph()
        p = doc.add_paragraph()
        p.add_run(table_name).bold = True
        add_table(doc, ["Column(s)", "Type/rule", "Why"], rows)

    # 4. Data flow
    add_heading(doc, "4. How data flows", level=1)
    doc.add_paragraph(
        "A manual reading, a device's FHIR POST, and a generator step all converge on the "
        "same service functions (services/readings.py): validate against the catalogue, "
        "classify as normal/flagged, convert to FHIR, write the Observation row(s), commit, "
        "then publish \"observations.recorded\" (app/core/events.py) with the patient, panel, "
        "and which measurements changed. Module 2 and Module 8 each subscribe to that event "
        "(commented example subscriptions are in events.py) instead of this module needing "
        "to know either of them exists."
    )
    doc.add_picture(str(flow_path), width=Cm(16))

    # 5. Measurement catalogue
    add_heading(doc, "5. Measurement catalogue and units", level=1)
    doc.add_paragraph(
        "One entry per measurement (fhir/loinc_codes.py): LOINC code, canonical (UCUM) unit, "
        "impossible range (reject outside it), normal range (for the Figma label), and the "
        "PhysioNet 2019 column Module 2 maps training features from."
    )
    catalogue_rows = [
        [m.key, m.loinc, m.unit or "-", f"{m.impossible_min}-{m.impossible_max}" if m.impossible_min is not None else "-",
         f"{m.normal_min}-{m.normal_max}" if m.normal_min is not None else "-", m.physionet_column or "-"]
        for m in loinc_codes.CATALOGUE.values()
    ]
    add_table(doc, ["Key", "LOINC", "Unit", "Impossible range", "Normal range", "PhysioNet column"], catalogue_rows, widths=[3, 2, 2, 3, 3, 3])
    doc.add_paragraph(
        "Unit conversion on input (always stored in the canonical unit above): °F -> °C, "
        "creatinine µmol/L -> mg/dL (÷ 88.4), lactate mg/dL -> mmol/L (÷ 9.0), "
        "glucose mmol/L -> mg/dL (× 18)."
    )
    doc.add_paragraph(
        "LOINC correction: the scaffold's placeholder for consciousness (ACVPU) was "
        "\"67775-7\", which is not a consciousness-related concept. It is corrected to "
        "80288-4 \"Level of consciousness\" - the code digital NEWS2 implementations use for "
        "the ACVPU component. Every other given code was checked against training knowledge "
        "and is correct; there is no live LOINC terminology service in this environment, so "
        "this is worth one final check against the official database before external use."
    )

    # 6. Validation + NEWS2
    add_heading(doc, "6. Validation rules and NEWS2, with the Ali Raza example", level=1)
    doc.add_paragraph(
        "fhir/validators.py rejects: missing value/unit/time, an unknown code, an impossible "
        "value (with the field name), a time more than 5 minutes in the future, a manual "
        "reading older than the patient's admission, an exact duplicate (409), and anything "
        "for a discharged patient. A value that is merely abnormal - not impossible - is "
        "ACCEPTED and flagged low/high/critical, never rejected; that label uses the exact "
        "Figma wording (\"High · normal is 60 to 100\", \"Low · top number under 100\", "
        "\"Fever · normal is 36.1 to 37.5\", \"New confusion is a warning sign\")."
    )
    doc.add_paragraph(
        "NEWS2 (services/news2.py, RCP 2017, SpO2 scale 1): Figma's mock shows \"NEWS2: 9\" "
        "for HR 118, BP 92/58, 38.9°C, RR 26, SpO2 91, confused. The officially scored "
        "NEWS2 for those exact values is 14, not 9 - the design text should be corrected. "
        "Worked example, part by part:"
    )
    result = compute_news2(
        respiratory_rate=26, spo2=91, supplemental_oxygen=False, systolic_bp=92,
        heart_rate=118, consciousness=Consciousness.CONFUSED, temperature=38.9,
    )
    add_table(
        doc, ["Parameter", "Value", "Points"],
        [
            ["Respiratory rate", "26 /min (>=25)", str(result.parts["respiratory_rate"])],
            ["SpO2", "91% (<=91, scale 1)", str(result.parts["spo2"])],
            ["Supplemental oxygen", "no", str(result.parts["supplemental_oxygen"])],
            ["Systolic BP", "92 mmHg (91-100)", str(result.parts["systolic_bp"])],
            ["Heart rate", "118 /min (111-130)", str(result.parts["heart_rate"])],
            ["Consciousness", "confused (not Alert)", str(result.parts["consciousness"])],
            ["Temperature", "38.9 C (38.1-39.0)", str(result.parts["temperature"])],
            ["Total", "-", str(result.total)],
        ],
    )
    doc.add_paragraph(f"Risk band: {result.risk_band} (>= 7). Red-flag parameters (scored 3 alone): {', '.join(result.red_flags)}.")

    # 7. FHIR
    add_heading(doc, "7. FHIR, explained simply", level=1)
    doc.add_paragraph(
        "FHIR (Fast Healthcare Interoperability Resources) is a standard JSON shape for "
        "clinical data, so any hospital system can read it without custom integration code. "
        "An \"Observation\" is one measurement: what was measured (a LOINC code), its value "
        "and unit (UCUM), who it's about, and when. SALUS stores both the normalised columns "
        "(fast queries, NEWS2, charts) and the original FHIR JSON (fhir_json) on every row."
    )
    doc.add_paragraph("Example - a single heart rate Observation:")
    example = doc.add_paragraph()
    example_run = example.add_run(
        '{\n  "resourceType": "Observation",\n  "status": "final",\n'
        '  "category": [{"coding": [{"system": "...observation-category", "code": "vital-signs"}]}],\n'
        '  "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}]},\n'
        '  "subject": {"reference": "Patient/<id>"},\n'
        '  "effectiveDateTime": "2026-06-01T21:40:00+00:00",\n'
        '  "valueQuantity": {"value": 118, "unit": "/min", "system": "http://unitsofmeasure.org", "code": "/min"}\n}'
    )
    example_run.font.name = "Consolas"
    example_run.font.size = Pt(8)
    doc.add_paragraph(
        "Blood pressure is a special case: FHIR represents it as one \"panel\" Observation "
        "(LOINC 85354-9) with systolic (8480-6) and diastolic (8462-4) as components, which "
        "this module both accepts and generates (fhir/converters.py: bp_panel_to_fhir / "
        "fhir_to_observation)."
    )

    # 8. Generator
    add_heading(doc, "8. The demo generator", level=1)
    for scenario in SCENARIOS.values():
        p = doc.add_paragraph()
        p.add_run(f"{scenario.key} ({scenario.duration_hours}h): ").bold = True
        p.add_run(scenario.description)
    doc.add_paragraph(
        "physionet_replay (a fourth, file-driven scenario) replays one PhysioNet 2019 "
        ".psv file from data/raw/ (git-ignored), mapping its columns through the same "
        "catalogue and skipping missing values; it raises a clear message instead of a "
        "stack trace if the file isn't present."
    )
    doc.add_picture(str(chart_path), width=Cm(16))
    doc.add_paragraph(
        "Speed: generator/simulator.py produces the whole scenario's reading stream up "
        "front (pure, seeded, deterministic), then generator/runner.py walks it in "
        "simulated-time order, sleeping interval_minutes/speed_factor real seconds between "
        "steps - speed_factor=240 turns an 8-hour case into a 2-minute demo. Every generated "
        "reading is saved through the exact same validation/FHIR/storage path as real data "
        "(source=generator), so the generator can never write a reading the rest of the "
        "system wouldn't also accept from a real monitor."
    )

    # 9. API reference
    add_heading(doc, "9. API reference", level=1)
    doc.add_paragraph("Full reference with example requests/responses: docs/api/module01_data_intake.md")
    add_table(
        doc, ["Method & path", "Who can call", "Key errors"],
        [
            ["POST /patients", "doctor, nurse", "422 invalid_sex/ward/bed, 409 bed_occupied"],
            ["GET /patients, GET /patients/{id}", "per access rule", "404 not_found, 403 forbidden"],
            ["POST /patients/{id}/discharge", "doctor", "409 already_discharged"],
            ["GET /wards/{id}/beds", "doctor, nurse", "-"],
            ["POST /patients/{id}/readings(/check)", "doctor, nurse", "422 impossible_value, 409 duplicate_reading/patient_discharged"],
            ["POST /patients/{id}/labs", "doctor, nurse", "same as readings, per result"],
            ["GET .../observations(/latest), /vitals-series", "per access rule", "-"],
            ["PATCH /observations/{id}/entered-in-error", "entering nurse or any doctor", "403 forbidden"],
            ["GET/POST /patients/{id}/allergies, PATCH /allergies/{id}", "per access rule / doctor, nurse", "-"],
            ["POST /fhir/Observation, POST /fhir (Bundle)", "doctor, nurse", "422 invalid_fhir, per-entry for batch"],
            ["GET /fhir/Observation(/{id}), GET /fhir/Patient/{id}", "doctor, nurse", "404 not_found"],
            ["GET /generator/scenarios, .../runs(/{id}), POST .../stop", "doctor, admin", "409 run_already_active/no_free_bed"],
        ],
        widths=[7, 4, 7],
    )

    # 10. File walkthrough
    add_heading(doc, "10. Files created/changed", level=1)
    doc.add_paragraph(f"{len(files)} files were created or changed for this task (from `git diff --name-only`):")
    add_table(doc, ["File", "What it contains"], [[f, describe_file(f)] for f in files], widths=[11, 7])

    # 11. Testing
    add_heading(doc, "11. Testing", level=1)
    doc.add_paragraph(
        "Tests live under backend/tests/m01_data_intake/ and backend/tests/m08_dashboard/ "
        "(the minimal patient/bed slice), using the same SAVEPOINT-rollback db_session "
        "fixture as every other module's tests."
    )
    add_table(
        doc, ["File", "Covers"],
        [
            ["test_catalogue.py", "Every measurement has a LOINC code; unit conversion; the consciousness code correction"],
            ["test_validators.py", "Every validation rule, both directions of each boundary, Figma-worded labels"],
            ["test_news2.py", "Every NEWS2 band + the Ali Raza worked example (= 14, not Figma's 9)"],
            ["test_fhir_converters.py", "Observation/BP-panel/AllergyIntolerance round trip, malformed input -> 422"],
            ["test_simulator.py", "Determinism for a seed, values always in range, scenario shape (eGFR 64->38), physionet_replay missing-file message"],
            ["test_readings_api.py", "Check vs save, duplicate 409, entered-in-error, access rules (ward/own-record/admin-403)"],
            ["test_fhir_api.py", "POST /fhir/Observation, Bundle batch vs transaction (all-or-nothing), search"],
            ["test_allergies.py", "Add/list/update, access rule"],
            ["test_runner.py", "The generator with a fake clock (no real sleeping), stop mid-run, event published after commit"],
            ["test_generator_api.py", "Start/list/get/stop, one-running-run-per-patient, create_patient admission"],
            ["m08_dashboard/test_patients.py", "Admit/list/discharge/bed lookup, bed_occupied, ward scoping"],
        ],
    )
    doc.add_paragraph("Real pytest + coverage output (app/modules/m01_data_intake):")
    pre = doc.add_paragraph()
    pre_run = pre.add_run(pytest_output.strip()[-4500:])
    pre_run.font.name = "Consolas"
    pre_run.font.size = Pt(8)
    doc.add_paragraph("ruff check . :")
    pre2 = doc.add_paragraph()
    pre2_run = pre2.add_run(ruff_output.strip() or "All checks passed!")
    pre2_run.font.name = "Consolas"
    pre2_run.font.size = Pt(8)

    # 12. How to run
    add_heading(doc, "12. How to run it (Windows)", level=1)
    doc.add_paragraph("Environment variables (names only - see backend/.env.example, never real values):")
    add_table(
        doc, ["Variable", "Purpose"],
        [
            ["DATABASE_URL / TEST_DATABASE_URL", "PostgreSQL connection string"],
            ["(none new) - reuses Module 9's JWT_SECRET etc.", "auth for every endpoint here"],
        ],
    )
    for line in [
        "docker compose up -d db",
        "cd backend && .venv\\Scripts\\activate",
        "pip install -r requirements/base.txt -r requirements/dev.txt",
        "alembic upgrade head",
        "python scripts/seed_auth.py --demo",
        "python scripts/seed_clinical.py --demo",
        "uvicorn app.main:app --reload",
        "pytest --cov=app/modules/m01_data_intake",
        "python -m app.modules.m01_data_intake.generator.runner --scenario ali_raza_sepsis --speed 240 --patient new",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    # 13. Limitations
    add_heading(doc, "13. Limitations and future work", level=1)
    for line in [
        "No real device/HL7 gateway - the FHIR API is ready for one, but nothing has been tested against an actual monitor.",
        "Only 3 fixed scenarios plus physionet_replay; more labs and a richer scenario library are future work.",
        "physionet_replay maps columns by name only - it does not validate the file's schema beyond that.",
        "Module 8 will later add explicit nurse/doctor-to-patient assignments; require_patient_access's ward/attending rule is a placeholder for that.",
        "The generator's background task lives in-process (asyncio) - a multi-worker production deployment would need a real task queue instead.",
        "No automatic unit detection on FHIR input beyond the catalogue's known alternate units (Fahrenheit, umol/L, etc.).",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    # 14. Viva questions
    add_heading(doc, "14. Viva questions and short answers", level=1)
    qa = [
        ("Why reject impossible values but only flag merely-abnormal ones?",
         "An impossible value (HR 400) is certainly bad data and would corrupt a model or chart; an abnormal-but-possible "
         "value (HR 118) is exactly the information a sepsis model needs to see, so rejecting it would hide the signal."),
        ("Why is the Figma mock's NEWS2 of 9 wrong, and what is correct?",
         "NEWS2 is an additive score across seven parameters; scoring each of HR 118, BP 92/58, 38.9C, RR 26, SpO2 91, "
         "and confused correctly against the official RCP 2017 table gives 3+3+0+2+2+3+1 = 14, not 9."),
        ("Why store both normalised columns and the raw FHIR JSON on every Observation?",
         "Normalised columns (value_num, unit, name) make NEWS2/charts/queries fast; the FHIR JSON is what the /fhir API "
         "returns unchanged and is what any future external integration actually needs."),
        ("Why does a duplicate reading return 409, not just get ignored or overwritten?",
         "Silently dropping or overwriting could hide a real second reading taken moments later, or a retried request "
         "succeeding twice - a 409 makes the caller (or nurse) decide, rather than guessing."),
        ("Why can admins run the demo generator but never read clinical data?",
         "Running a demo for an audience is an administrative/operational action; reading a specific patient's vitals is "
         "clinical access, which this system reserves for doctors/nurses on that patient's case (or the patient)."),
        ("Why generate the whole scenario's readings up front instead of computing them step by step live?",
         "generator/simulator.py is pure and seeded, so the exact same seed always produces the exact same stream - "
         "useful for tests and for a demo that needs to hit specific numbers (eGFR 64->38) reliably."),
        ("Why does the generator write through the same save path as a real nurse Save?",
         "So the generator can never produce a reading the system wouldn't also accept from a real device - it is a "
         "test of the real validation path, not a shortcut around it."),
        ("What stops two readings being saved for the same patient/measurement/time twice?",
         "A unique constraint on (patient_id, code, effective_at, source) at the database level, checked explicitly "
         "before insert so the API can return a clear 409 rather than a raw constraint-violation error."),
        ("Why is blood pressure one FHIR resource with two components instead of two Observations?",
         "That is literally how FHIR models a panel measurement (LOINC 85354-9) - systolic and diastolic were taken "
         "together as one reading, and the standard represents that togetherness as components, not two unrelated rows."),
        ("Why publish an event instead of Module 1 calling Module 2/8 directly?",
         "So Module 1 never needs to import or know about Module 2 or 8 - either can subscribe later (or not at all) "
         "without this module's code changing, and a failing subscriber can never break the save that triggered it."),
        ("Why is beds/patients built here instead of waiting for Module 8?",
         "Module 1 cannot record a reading without something to attach it to - this is the smallest possible slice "
         "(admit, discharge, bed lookup) that unblocks Module 1 without pre-deciding Module 8's full design."),
        ("Why does a manual reading reject a time before admission, but the generator doesn't need that check?",
         "A nurse typing a wrong date is a data-entry mistake worth catching; the generator legitimately backfills a "
         "whole scenario's history starting from the patient's own (simulated) admission, so the same rule doesn't apply."),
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

    out_path = REPORTS_DIR / "SALUS_Module01_Data_Intake.docx"
    doc.save(out_path)
    return out_path


if __name__ == "__main__":
    path = build()
    print(f"\nWrote {path}")
