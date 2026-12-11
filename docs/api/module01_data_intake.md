# Module 1 - Data Intake & Demonstration Generator (+ the minimal Module 8 patient/bed slice it needs)

All paths are relative to `API_PREFIX` (`/api/v1` by default). Every error
response uses the same shape as Module 9:

```json
{ "error": { "code": "impossible_value", "message": "Heart rate is implausibly high.", "fields": { "heart_rate": "Must be at most 300 /min." } } }
```

`fields` only appears for validation-style errors tied to a specific input.
The FHIR endpoints (`/fhir/...`) both accept and return
`application/fhir+json` instead of this shape, except for their own errors,
which still use it.

Swagger/Redoc for the live backend: `GET /docs`, `GET /redoc`.

## Access rule (every patient-scoped endpoint)

`require_patient_access` (added to `m09_auth_rbac/permissions.py`) is the one
place this is enforced:

- **doctor / nurse** - patients in their own ward (`staff_profiles.ward_id`)
  or where they are the attending doctor.
- **patient** - only the patient record linked to their own user account
  (`patients.user_id`).
- **admin** - never (403). Admins manage accounts/settings, not clinical data
  - the one exception is starting/stopping a demo generator run, which
    doesn't read back any clinical data itself.

## Endpoint table

| Method & path | Figma screen | Who can call | Notes |
|---|---|---|---|
| `POST /patients` | - | doctor, nurse | admit; bed must be free and in that ward |
| `GET /patients?ward_id=&q=` | - | doctor, nurse | defaults to the caller's own ward |
| `GET /patients/{patient_id}` | 21 | per the access rule | |
| `POST /patients/{patient_id}/discharge` | - | doctor | frees the bed |
| `GET /wards/{ward_id}/beds?free=true` | 20 (bed picker) | doctor, nurse | |
| `POST /patients/{patient_id}/readings/check` | 20 | doctor, nurse | validates, does NOT save |
| `POST /patients/{patient_id}/readings` | 20 | doctor, nurse | saves one panel, returns NEWS2 |
| `POST /patients/{patient_id}/labs` | - | doctor, nurse | one or more lab results |
| `GET /patients/{patient_id}/observations?name=&category=&from=&to=&limit=` | 21 | per the access rule | newest first |
| `GET /patients/{patient_id}/observations/latest` | 21 | per the access rule | latest value of each measurement |
| `GET /patients/{patient_id}/vitals-series?names=&hours=` | 21 (chart) | per the access rule | for charts / Module 2 |
| `PATCH /observations/{observation_id}/entered-in-error` | - | the nurse who entered it, or any doctor | never deletes |
| `GET /patients/{patient_id}/allergies` | - | per the access rule | |
| `POST /patients/{patient_id}/allergies` | - | doctor, nurse | |
| `PATCH /allergies/{allergy_id}` | - | doctor, nurse | |
| `POST /fhir/Observation` | - | doctor, nurse | single FHIR Observation (or BP panel) |
| `POST /fhir` | - | doctor, nurse | Bundle, `type`: `batch` or `transaction` |
| `GET /fhir/Observation?patient=&code=&date=` | - | doctor, nurse | FHIR searchset Bundle |
| `GET /fhir/Observation/{observation_id}` | - | doctor, nurse | |
| `GET /fhir/Patient/{patient_id}` | - | doctor, nurse | |
| `GET /generator/scenarios` | - | doctor, admin | |
| `POST /generator/runs` | - | doctor, admin | `patient_id` or `create_patient: true` |
| `GET /generator/runs` / `GET /generator/runs/{run_id}` | - | doctor, admin | |
| `POST /generator/runs/{run_id}/stop` | - | doctor, admin | |

---

## `POST /patients`

Admits a patient into a free bed.

**Request**
```json
{
  "full_name": "Ali Raza", "date_of_birth": "1958-03-14", "sex": "male",
  "weight_kg": 78, "ward_id": "...", "bed_id": "...",
  "admission_reason": "Community-acquired pneumonia", "attending_doctor_id": "..."
}
```

**Response 201** - the patient, including the generated `mrn` (`"SAL-000123"`).

**Errors**: `422 invalid_sex`, `422 invalid_ward`, `422 invalid_bed`,
`409 bed_occupied`.

## `POST /patients/{patient_id}/readings/check`

Validates a reading panel **without saving it** - the live feedback Figma 20
shows while the nurse is typing.

**Request** (every field optional, at least one required)
```json
{
  "heart_rate": 118, "systolic_bp": 92, "diastolic_bp": 58, "temperature": 38.9,
  "temperature_unit": "C", "respiratory_rate": 26, "spo2": 91,
  "consciousness": "confused", "supplemental_oxygen": false
}
```

**Response 200**
```json
{
  "fields": [
    { "key": "heart_rate", "value": 118, "unit": "/min", "flags": ["high"], "label": "High · normal is 60 to 100" },
    { "key": "systolic_bp", "value": 92, "unit": "mm[Hg]", "flags": ["low"], "label": "Low · top number under 100" },
    { "key": "consciousness", "value": 0, "unit": "", "flags": ["critical"], "label": "New confusion is a warning sign" }
  ],
  "out_of_range_count": 6, "out_of_range_total": 6,
  "summary": "6 of 6 readings outside the safe range",
  "news2": { "total": 14, "parts": { "respiratory_rate": 3, "spo2": 3, "supplemental_oxygen": 0, "systolic_bp": 2, "heart_rate": 2, "consciousness": 3, "temperature": 1 }, "red_flags": ["respiratory_rate", "spo2", "consciousness"], "risk_band": "high" }
}
```

`news2` is only present when all 7 NEWS2 inputs are given (heart rate,
systolic BP, temperature, respiratory rate, SpO2, consciousness, plus
`supplemental_oxygen`, which always has a value).

**Errors**: `422 missing_value`, `422 unknown_measurement`, `422 invalid_unit`,
`422 impossible_value` (diastolic >= systolic is reported under this code,
field `diastolic_bp`).

## `POST /patients/{patient_id}/readings`

Same validation as `/readings/check`, then saves every value as one panel
(one transaction, one shared `panel_id`), converts each to FHIR, and
publishes `"observations.recorded"` after the commit.

**Response 200**
```json
{
  "panel_id": "...",
  "observations": [ { "id": "...", "name": "heart_rate", "code": "8867-4", "category": "vital_signs", "value_num": 118.0, "value_text": null, "unit": "/min", "flags": ["high"], "effective_at": "2026-...", "source": "manual", "status": "final" } ],
  "news2": { "total": 14, "...": "..." },
  "saved_at": "2026-06-01T21:40:00Z", "saved_by": "Sadia Batool"
}
```

**Errors**: everything `/readings/check` can return, plus `409
duplicate_reading` (exact same patient+code+time+source already recorded),
`409 patient_discharged`, `422 effective_at_in_future` (>5 min ahead),
`422 effective_at_before_admission` (manual entry only).

## `POST /patients/{patient_id}/labs`

```json
{ "results": [ { "name": "lactate", "value": 2.6, "unit": "mmol/L", "measured_at": "2026-..." } ] }
```
Response: `list[ObservationOut]` (same shape as above). Same error codes as
`/readings`, applied per result.

## `GET /patients/{patient_id}/observations/latest`

One row per measurement name (its newest), plus `age_seconds` - what the
Figma 21 timeline's "Readings recorded" line and any "stale data" warning
would use.

## `PATCH /observations/{observation_id}/entered-in-error`

```json
{ "reason": "wrong patient selected" }
```
Sets `status=entered_in_error` and records `error_reason` - the row is
never deleted, so the patient's history stays complete. Audit-logged.

**Errors**: `403 forbidden` (neither the entering nurse nor a doctor),
`404 not_found`.

## `POST /fhir` (Bundle)

```json
{
  "resourceType": "Bundle", "type": "transaction",
  "entry": [ { "resource": { "resourceType": "Observation", "...": "..." } } ]
}
```

`type: "batch"` - each entry succeeds or fails independently; the response
lists a per-entry `status`, and anything that saved stays saved.
`type: "transaction"` - the first failing entry aborts the whole Bundle (a
full rollback) and the response is `422` with every entry's status.

## `POST /generator/runs`

```json
{ "scenario": "ali_raza_sepsis", "create_patient": true, "speed_factor": 240, "interval_minutes": 15, "seed": 1 }
```
`create_patient: true` admits a new simulated patient from the scenario's
own template (needs a free bed somewhere); otherwise pass `patient_id` for
an existing one. `speed_factor` 1-600 (240 = an 8-hour case in 2 minutes).
Runs in the background; only one `running` run per patient at a time.

**Errors**: `422 unknown_scenario`, `422 invalid_speed_factor`, `422
patient_required`, `409 no_free_bed`, `409 run_already_active`.

## `POST /generator/runs/{run_id}/stop`

Marks the run `stopped` and cancels its background task (best-effort - the
authoritative stop is the status flag itself, which the runner checks on
every single step regardless of whether cancellation lands in time).

**Errors**: `404 not_found`, `409 not_running`.

---

## Figma screen -> endpoint mapping

| Figma screen | Endpoint(s) |
|---|---|
| 20 Record readings | `POST /patients/{id}/readings/check`, `POST /patients/{id}/readings`, `GET /wards/{id}/beds` |
| 21 Patient timeline | `GET /patients/{id}/observations`, `GET /patients/{id}/observations/latest`, `GET /patients/{id}/vitals-series` |

## Measurement keys

See `app/modules/m01_data_intake/fhir/loinc_codes.py` for the full catalogue
(LOINC code, canonical unit, impossible/normal range, PhysioNet column).
Vitals: `heart_rate`, `systolic_bp`, `diastolic_bp`, `mean_bp`,
`temperature`, `spo2`, `consciousness`, `fio2`. Labs: `lactate`,
`creatinine`, `egfr`, `wbc`, `platelets`, `bilirubin_total`, `glucose`,
`bun`, `potassium`, `sodium`, `hemoglobin`, `ast`, `alt`, `ph`, `pco2`,
`hco3`.
