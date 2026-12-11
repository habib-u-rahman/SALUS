# docs/api/

Convention: one Markdown file per backend module, documenting its
`/api/v1/...` endpoints (method, path, request/response shape, which
roles may call it). Create the file when a module's routes stop being
stubs - an empty/placeholder endpoint doc is more misleading than no doc.

| File | Module |
|---|---|
| `module01_data_intake.md` | Module 1 Data Intake (+ Module 8 patients/beds slice) |
| `m02-sepsis-prediction.md` | Module 2 Sepsis Prediction |
| `m03-prescription-recognition.md` | Module 3 Prescription & Medicine Recognition |
| `m04-riskbridge.md` | Module 4 RiskBridge |
| `m05-agents-workflow.md` | Module 5 Multi-Agent Workflow |
| `m06-assistant-rag.md` | Module 6 Plain-Language Reports & Assistant |
| `m07-patient-portal.md` | Module 7 Patient Portal (+ minimum Module 4 RiskBridge and Module 3 Prescription Recognition slices) |
| `m08-dashboard.md` | Module 8 Doctor & Nurse Dashboard |
| `module09_auth.md` | Module 9 Login & Role-Based Access (+ Module 10 account approval) |
| `m10-admin.md` | Module 10 Admin Panel |

Until a module has real endpoints, its interactive docs are still always
available at `/docs` (Swagger UI) and `/redoc` on the running backend.
