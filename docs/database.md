# Database

PostgreSQL, one Alembic migration chain (`backend/app/db/migrations`).
All primary keys are UUIDs; every table has `created_at` / `updated_at`.

| Table | Module | Purpose | Key foreign keys |
|---|---|---|---|
| `users` | 9 | Accounts, role, status, lockout | - |
| `patient_profiles` | 9 | Date of birth and gender from registration | `user_id → users` |
| `staff_profiles` | 9 | PMDC / staff ID, ward, automatic checks, review decision | `user_id → users`, `ward_id → wards` |
| `email_codes`, `password_reset_tokens`, `refresh_tokens` | 9 | Hashed one-time codes and rotating refresh tokens | `user_id → users` |
| `wards` | 8 | Wards and departments | - |
| `beds` | 8 | Beds per ward (`is_icu`) | `ward_id → wards` |
| `patients` | 8 | Clinical record: MRN, demographics, bed, admission/discharge, `is_simulated` | `user_id → users` (portal login, optional), `ward_id`, `bed_id` |
| `assignments` | 8 | Doctor/nurse ↔ patient, current while `unassigned_at` is null | `patient_id`, `user_id` |
| `observations` | 1 | Every vital sign / lab value with LOINC code, unit, time, source, original FHIR resource; unique per patient + code + time | `patient_id`, `recorded_by → users` |
| `predictions` | 2 | Risk, confidence, model, qSOFA, NEWS2, per-factor contributions, window | `patient_id` |
| `alerts` | 8 | Severity, status, reasoning trace, latest/peak risk, occurrence count, acknowledge / escalate / resolve by whom and when | `patient_id`, `prediction_id`, `*_by → users` |
| `settings` | 10 | Admin-editable runtime settings (JSON values) | `updated_by → users` |
| `audit_logs` | 10 | Every sign-in and important action (never secrets) | `actor_user_id → users` |

Deleting a patient cascades to their assignments, observations,
predictions and alerts.

Entity-relationship and flow diagrams for Module 9 are in
`docs/diagrams/module09/`.
