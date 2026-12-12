# Module 8: Doctor & Nurse Dashboard

## Who sees which patient (enforced on the server)

| Role | Patients |
|---|---|
| doctor | patients in their ward, patients they attend, patients assigned to them |
| nurse | patients in her ward and patients assigned to her |
| patient | own record only (`GET /dashboard/me`) |
| admin | no clinical records |

A patient outside a user's scope returns 404 (its existence is not revealed).
The rule extends Module 9's `require_patient_access` with active nurse
assignments.

## Dashboard views

Admission, discharge and readings use Module 1/8's patient and observation
endpoints (`POST /patients`, `POST /patients/{id}/discharge`,
`POST /patients/{id}/readings`, `POST /patients/{id}/labs`,
`GET /patients/{id}/vitals-series`). The dashboard adds:

| Method | Path | Roles | Purpose |
|---|---|---|---|
| GET | `/dashboard/patients?mine=` | doctor, nurse | Visible admitted patients, highest risk first, with latest vitals, risk + 1-hour change, open alert, nurse, running generator run; `mine=true` gives only patients assigned to the caller |
| GET | `/dashboard/me` | patient | Own record |
| GET | `/dashboard/nurses` | doctor | Active nurses of the doctor's ward |
| GET | `/dashboard/admission-options` | doctor | Ward, free beds, nurses and sex values for the admission form |
| GET | `/dashboard/generator-targets` | doctor, admin | Admitted patients a generator run can be started for |
| GET | `/dashboard/patients/{id}` | doctor, nurse | Full record |
| PUT | `/dashboard/patients/{id}/nurse` | doctor | `{nurse_id}` - assign or reassign the nurse |
| GET | `/dashboard/patients/{id}/risk-history?hours=12` | doctor, nurse | Scores over time (chart) |
| GET | `/dashboard/patients/{id}/early-warning` | doctor, nurse | Model crossing vs qSOFA and NEWS2, with the lead in hours (negative when the model was later) |
| GET | `/dashboard/patients/{id}/timeline` | doctor, nurse | Admission, risk milestones, alerts and staff actions, manual readings |
| GET | `/dashboard/patients/{id}/fhir` | doctor, nurse | FHIR Bundle (Patient + all Observations) |

## Alerts

| Method | Path | Roles | Rule |
|---|---|---|---|
| GET | `/alerts?status=open\|resolved\|all&patient_id=` | doctor, nurse | |
| GET | `/alerts/{id}` | doctor, nurse | includes `reasoning_trace` |
| POST | `/alerts/{id}/acknowledge` | doctor, nurse | only a `new` alert |
| POST | `/alerts/{id}/escalate` | nurse | `{note?}` - from `new` or `acknowledged` |
| POST | `/alerts/{id}/resolve` | doctor | `{note}` (required: what was done) |

Raising rules (`services/alerts.py`): nothing below the admin threshold;
one open alert per patient (later scores update it); a quiet period after
resolution (admin setting); ≥ 90 % risk is critical. A new alert is also
emailed to the ward's doctors (`services/notifications.py`).

`reasoning_trace`: `{prediction_id, model, risk_score, confidence, threshold,
scored_at, window, factors[{label, display, reason, weight, observation_id}],
trends[], qsofa{score, criteria[]}, news2, missing[], medicines}`.

## Live channel

`ws://<host>/ws/dashboard?token=<access token>` (closed with 1008 if the
token is invalid). Messages: `{"type", "patient_id", "data"}` with types
`connected`, `observation.created`, `prediction.created`, `alert.raised`,
`alert.updated`, `alert.acknowledged`, `alert.escalated`, `alert.resolved`.
Module 1 publishes `observations.recorded` on the internal event bus after
every save; Module 2 scores the patient and the result is pushed here. Send `ping` to receive `pong`. Each user only receives
events for patients they may see; administrators receive all.
