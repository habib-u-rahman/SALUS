# Module 7 - Patient Portal (+ the minimum Module 4 RiskBridge and Module 3 Prescription Recognition slices it needs)

All paths are relative to `API_PREFIX` (`/api/v1` by default). Every error
response uses the same shape as the rest of the backend:

```json
{ "error": { "code": "ask_your_doctor", "message": "This medicine was prescribed by a doctor - ask them before changing the dose.", "fields": null } }
```

Swagger/Redoc for the live backend: `GET /docs`, `GET /redoc`.

## "Me vs family member" routing

Every patient-scoped GET/action in this module is registered under **two**
paths that call the same handler:

- `GET /portal/medicines` - acts on the signed-in patient's own record.
- `GET /portal/patients/{patient_id}/medicines` - acts on a family member's
  record, named explicitly.

`patient_id: uuid.UUID | None = None` is the one parameter shared by both
routes. `resolve_portal_patient()` (`services/access.py`) turns it into a
`Patient`: `None` -> `get_or_create_portal_patient()` (creates the portal
`Patient` row on first use, Figma's implicit "your account already has a
record"); a real id -> `require_portal_access()`, which enforces the rules
below. A handful of write endpoints (medicine create, dose log, scans) take
the same optional `patient_id` so a parent can act on a dependent's record
through the same two paths.

**Access rules** (`app/modules/m09_auth_rbac/permissions.py`, `check_portal_access`):

| Caller | Can read | Can write |
|---|---|---|
| The patient themself | own record | own record |
| A family member with an ACTIVE `family_link`, target has their own account | yes | **no** - "Only they can change their own medicines - you can view them, but not edit them." |
| A family member with an ACTIVE `family_link`, target is a dependent (no account) | yes | yes - nobody else can act for a dependent |
| A family member whose link is `REMOVED`/`INVITED`/`DECLINED` | 403 | 403 |
| Doctor / nurse / admin | 403 | 403 - Module 8 is where staff see medicines clinically |

## Endpoint table

| Method & path | Figma screen | Who can call | Notes |
|---|---|---|---|
| `GET /portal/home` + `/portal/patients/{id}/home` | 09 | patient | greeting, today's doses, warnings summary |
| `GET /portal/medicines` + `/patients/{id}/medicines` | 09, 10 | patient | `q`, `status` filters |
| `GET /portal/medicines/{medicine_id}` | 10 | patient (own/family) | full detail |
| `POST /portal/medicines` + `/patients/{id}/medicines` | 12 | patient | create; re-runs the safety check |
| `PATCH /portal/medicines/{medicine_id}` | 10 | patient | 403 `ask_your_doctor` if doctor-prescribed |
| `POST /portal/medicines/{medicine_id}/stop` | 10 | patient | 409 if already stopped |
| `GET /portal/prescribers` + `/patients/{id}/prescribers` | 10 | patient | distinct doctors who prescribed this patient something |
| `GET /portal/medicine-search?q=` | 12 | patient | brand/generic typo-tolerant search |
| `GET /portal/options` | 12, 16 | patient | form/frequency/timing/relationship enum values |
| `POST /portal/medicine-scans` + `/patients/{id}/medicine-scans` | 11 | patient | multipart upload, runs the recognizer |
| `GET /portal/medicine-scans/{scan_id}` | 12 | patient (own/family) | candidates + raw text |
| `GET /portal/medicine-scans/{scan_id}/image` | 11 | patient (own/family) | streams the photo, never a public URL |
| `POST /portal/medicine-scans/{scan_id}/discard` | 11 | patient | |
| `GET /portal/warnings` + `/patients/{id}/warnings` | 09, 13 | patient | default `status=open` |
| `GET /portal/warnings/{warning_id}` | 13 | patient (own/family) | |
| `POST /portal/warnings/{warning_id}/acknowledge` | 13 | patient | |
| `GET /portal/reminders` + `/patients/{id}/reminders` | 14 | patient | includes a `is_prn=true` row with `id=null` for when-needed medicines |
| `POST /portal/reminders` | 14 | patient | |
| `PATCH /portal/reminders/{reminder_id}` | 14 | patient | |
| `DELETE /portal/reminders/{reminder_id}` | 14 | patient | soft: sets `active=false` |
| `GET /portal/doses/today` + `/patients/{id}/doses/today` | 09, 14 | patient | |
| `POST /portal/doses/{dose_id}/taken` | 14 | patient | |
| `POST /portal/doses/{dose_id}/skip` | 14 | patient | |
| `POST /portal/doses/log` + `/patients/{id}/doses/log` | 14 | patient | manual/PRN log, already `taken` |
| `GET /portal/adherence/week` + `/patients/{id}/adherence/week` | 14 | patient | 7-day rolling window including today |
| `GET /portal/doses/history` + `/patients/{id}/doses/history` | 14 | patient | `from`/`to`/`medication_id` filters |
| `GET /portal/notifications` | - | patient | `unread` filter |
| `POST /portal/notifications/{id}/read` | - | patient | |
| `POST /portal/notifications/read-all` | - | patient | |
| `GET /portal/family` | 16 | patient | cared-for list, sent/received invites |
| `POST /portal/family/invites` | 16 | patient | always `200` either way (no account enumeration) |
| `POST /portal/family/invites/{token}/accept` | 16 | patient | |
| `POST /portal/family/invites/{token}/decline` | 16 | patient | |
| `POST /portal/family/dependents` | 16 | patient | 422 `not_a_dependent` if 18+ |
| `DELETE /portal/family/links/{link_id}` | 16 | patient (owner or the linked patient) | |

---

## `GET /portal/home`

**Response 200**
```json
{
  "full_name": "Ayesha Khan",
  "greeting": "Good morning",
  "date": "2026-06-10",
  "open_warnings_count": 1,
  "top_warning_title": "Brufen and Disprin may not be safe together",
  "today_doses": [
    { "scheduled_dose_id": "...", "time": "9:00 AM", "medicine_name": "Concor", "dose_text": "1 tablet", "timing_note": null, "status": "taken" }
  ],
  "today_taken": 3,
  "today_total": 5,
  "medicines_total": 5,
  "prescriber_groups": [
    { "label": "Dr. Imran Qureshi · Diabetes Clinic", "count": 3 },
    { "label": "Added by me", "count": 2 }
  ],
  "unread_notifications": 2
}
```

## `POST /portal/medicines`

```json
{
  "brand_name": "Panadol", "generic_name": "paracetamol", "strength": "500 mg", "form": "tablet",
  "dose_text": "1 tablet", "frequency": "once_daily", "timing": "any", "prescriber_type": "self"
}
```
`prescriber_type` is `"self" | "salus_doctor" | "external"`; `salus_doctor`
requires `prescriber_user_id`, `external` requires `prescriber_name` - both
enforced by a `model_validator`, 422 otherwise. Every create/update/stop
re-runs `recheck_patient_medicines()` (see below) before returning, so
`current_safety` in the response is always fresh.

**Errors:** `422 validation_error`, `403 ask_your_doctor` (edit/stop on a
doctor-prescribed medicine), `409 already_stopped`.

## `POST /portal/medicine-scans`

`multipart/form-data`: `kind` (`"box_or_strip" | "prescription"`) + `file`.
Validates the upload is really a JPG/PNG by opening it with Pillow
(`Image.verify()`), not by trusting the extension or declared content-type;
saves it under a random filename (`uploads/scans/<patient_id>/<uuid>.<ext>`),
never the original name. Runs `DemoRecognizer` (Tesseract OCR + a brand-name
table, `app/modules/m03_prescription_recognition/`); with no Tesseract
binary installed (this dev environment), it always returns `[]` and the scan
status is `needs_manual_entry` - exactly the fallback Figma 12 designs for.
Uploading never creates a medicine by itself; the client still calls
`POST /portal/medicines` with `scan_id` set, which marks the scan
`confirmed` and records `source: photo_box | photo_prescription`.

**Errors:** `422 invalid_file_type`, `422 file_too_large`
(`MEDICINE_SCAN_MAX_MB`, default 10).

## Safety checking (`recheck_patient_medicines`)

Runs after every medicine add/edit/stop, over every active medicine on the
patient's record:

1. **Pairwise interactions** - `app/modules/m04_riskbridge/services/interactions.py`,
   `LocalInteractionProvider` reading `data/interactions_demo.csv` (12 hand-curated
   pairs, including ibuprofen+aspirin -> Figma 13's exact "Brufen and Disprin
   may not be safe together" scenario).
2. **Duplicate ingredients** - two active medicines sharing the same
   `generic_name` (e.g. Panadol + Calpol, both paracetamol).
3. **Allergy matches** - Module 1's `patient_allergies`, substring match
   against generic/brand name.

Each pass opens, updates, or reopens a `MedicationWarning`; anything no
longer found this run is marked `resolved`. Each medicine's `current_safety`
is then recomputed: `unsafe` if any open warning on it is `major`, `check`
if any is open at all, else `safe`. New/reopened warnings produce a
`WARNING_NEW` notification for the patient (not for family members). The
whole recompute is one call, so a session with `autoflush=False` (this app's
default, `app/db/session.py`) needs an explicit `db.flush()` between writing
the warnings and re-querying them - a bug this module's own test suite
caught and fixed (see Testing, below).

**Why not RxNav:** the Figma mock cites "RxNav" as the interaction source,
but NLM switched off RxNav's drug interaction API on 2 January 2024, so it
cannot be used. `data/interactions_demo.csv` stands in for it; Module 4 will
add a `DDInterProvider` behind the same `InteractionProvider` protocol
(`services/interactions.py`) with no change needed in this module's caller -
at that point the Figma source label should read "SALUS (DDInter)" instead
of "RxNav".

## Reminders, dose generation, and adherence

`app/scheduler/jobs.py` runs three functions on an `AsyncIOScheduler`
interval (every 5 minutes): `generate_due_doses` (creates `ScheduledDose`
rows for the next 24h from every active `Reminder`, idempotent via the
`(reminder_id, due_at)` unique constraint), `notify_due_doses` (one
`dose_due` notification per dose per recipient, checked against existing
notifications so a re-run never double-sends), and `mark_missed_doses`
(anything still `due` 2h past its time becomes `missed`, notifying the
patient and any family member with `can_get_reminders=true`). All three take
`(db, now)` so tests call them with a fixed clock instead of the real one.

`GET /portal/adherence/week` covers the rolling 7 days up to and including
today; only doses whose time has already passed count (a dose due later
today isn't a missed dose yet, even while still `status=due`). The seeded
demo week (`scripts/seed_portal.py`) comes out to **91% (30 of 33)**.

## `GET /portal/family`

```json
{
  "cared_for": [
    { "patient_id": "...", "link_id": "...", "full_name": "Hira Khan", "relationship": "daughter",
      "age_years": 9, "next_dose_text": null, "open_warnings_count": 0, "is_dependent": true }
  ],
  "invites_sent": [],
  "invites_received": []
}
```

`POST /portal/family/invites` matches the contact (email or normalized PK
mobile number) against an active patient account, but **always returns the
same generic message either way** (`"If that contact has a SALUS account,
an invite has been sent."`) - the route never reveals whether a match was
found, so it can't be used to discover which contacts have SALUS accounts.
`cannot_invite_self` and `already_linked` are still surfaced, since those
describe the caller's own request, not the target's account. The accept
token is stored only hashed (`invite_token_hash`, same pattern as Module 9's
password-reset tokens) and delivered by email plus an in-app `Notification`
whose `data.token` backs the "Accept" button - it is never returned by any
list endpoint.

`POST /portal/family/dependents` adds a child with no account of their own
(Figma 16: "A parent can add a child under 18 directly") - `422
not_a_dependent` if the date of birth implies 18 or older.

---

## Figma-vs-reality notes

- **RxNav -> "SALUS (DDInter)"** - see Safety checking above; the Figma
  source label is aspirational until Module 4 plugs in a real DDInter
  provider.
- **ReminderLog + DoseLog -> one `ScheduledDose` table** - the two logs the
  Figma data model implies collapse into one table with a `status` enum
  (`due | taken | missed | skipped`); a manually-logged PRN dose is simply a
  row with `reminder_id=null` and `status=taken` already set.
- **A reminder-less PRN medicine still gets a reminders-list row** -
  `GET /portal/reminders` adds a synthetic `{id: null, is_prn: true, timing_note:
  "taken only when needed"}` row for any active `when_needed` medicine with
  no `Reminder` of its own, so Figma 14's "when needed" row has something to
  render even though there's no real reminder behind it.

## Testing

```
pytest tests/m07_patient_portal tests/m04_riskbridge tests/m03_prescription_recognition --cov=app.modules.m07_patient_portal -q
```
303 tests pass across the full backend suite; `m07_patient_portal` itself is
at 93% coverage (target was 85%). The suite caught one real production bug
before it shipped: `recheck_patient_medicines` recomputed `current_safety`
from a query that ran before the warnings it had just written were flushed
(the app's sessions are `autoflush=False`), so a brand-new `major` warning
could leave its medicine marked `safe` - fixed with an explicit `db.flush()`
(`app/modules/m04_riskbridge/services/safety_check.py`).

## How to run

```
alembic upgrade head
python scripts/seed_auth.py
python scripts/seed_clinical.py
python scripts/seed_portal.py
uvicorn app.main:app --reload
```
`seed_portal.py` creates Ayesha Khan (5 medicines, reminders, a week of dose
history at 91%/30-of-33 adherence) plus her family: Rashid Khan (father,
own account) and Hira Khan (9, dependent).

## Limitations / future work

- `LocalInteractionProvider` covers 12 hand-picked pairs - a real deployment
  needs Module 4's DDInter-backed provider.
- `pk_brand_map.csv` (~40 brands) is a demo list and needs verification
  against the DRAP register before clinical use.
- The demo recognizer has no OCR available in this dev environment
  (Tesseract not installed) - it always falls back to `needs_manual_entry`;
  Module 3's real CNN/OCR recognizer replaces it behind the same
  `Recognizer` protocol with no caller changes.
- `GET /portal/medicine-scans/{id}/image` streams from local disk
  (`UPLOADS_DIR`) - a production deployment should move this to object
  storage with signed URLs.

## Viva questions

1. Why does almost every endpoint in this module exist at two paths
   instead of one with a required `patient_id`?
2. Walk through what happens, end to end, when a patient adds Disprin to a
   list that already has Brufen on it.
3. Why can a family member read but never edit a real patient's medicines,
   while they *can* edit a dependent's?
4. What's stored for a family invite token, and why not the plaintext?
5. Why was RxNav replaced, and what interface lets Module 4 swap in a real
   provider later without touching this module?
6. Why does `adherence_week` exclude a dose that's due later today, even
   though its status is still `due`?
7. What bug did the test suite catch in `recheck_patient_medicines`, and
   why did it only show up under this app's session configuration?
8. Why is the uploaded scan's file saved under a random UUID name instead
   of the original filename?
9. How does the system decide a when-needed medicine still needs a row on
   the reminders screen even though it has no `Reminder` record?
10. Why does `invite_family_member` always return the same message instead
    of telling the caller whether a match was found?
