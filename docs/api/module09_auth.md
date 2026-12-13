# Module 9 - Login & Role-Based Access (+ Module 10 account approval)

All paths are relative to `API_PREFIX` (`/api/v1` by default). Every error
response uses the same shape:

```json
{ "error": { "code": "invalid_credentials", "message": "Incorrect email or password.", "fields": { "email": "..." } } }
```

`fields` only appears for validation-style errors tied to a specific input.
Unexpected extra keys (`seconds_left`, `minutes_left`, `reason`, `admin_message`)
are added under `error` for the few errors that carry extra context (see below).

Swagger/Redoc for the live backend: `GET /docs`, `GET /redoc`.

## Endpoint table

| Method & path | Figma screen | Who can call | Notes |
|---|---|---|---|
| `GET /auth/options` | 02-04 (dropdowns) | anyone | genders, departments, wards |
| `POST /auth/register` | 02, 03, 04 | anyone | discriminated union on `role` |
| `POST /auth/verify-email` | 05 | anyone | 6-digit code |
| `POST /auth/resend-code` | 05 | anyone | 60s cooldown, 5/hour |
| `POST /auth/login` | 01 | anyone | |
| `POST /auth/token` | - | anyone | OAuth2 form, for Swagger's Authorize button |
| `POST /auth/refresh` | - | anyone with a refresh token | rotates the pair |
| `POST /auth/logout` | - | anyone with a refresh token | revokes one session |
| `POST /auth/logout-all` | - | any signed-in user | revokes every session |
| `POST /auth/forgot-password` | 07 | anyone | always 200 |
| `GET /auth/reset-password/validate` | 08 | anyone | checks a token before showing the form |
| `POST /auth/reset-password` | 08 | anyone with a valid token | |
| `GET /users/me` | - | any signed-in user | |
| `PATCH /users/me` | - | any signed-in user | full_name, mobile_number only |
| `POST /users/me/change-password` | - | any signed-in user | |
| `GET /admin/account-requests` | 32 | admin | tabs, search, counts |
| `GET /admin/account-requests/recent-decisions` | 32 | admin | last 24h panel |
| `GET /admin/account-requests/{user_id}` | 33 | admin | detail + automatic checks |
| `PATCH /admin/account-requests/{user_id}` | 33 | admin | correct fields before approving |
| `POST /admin/account-requests/{user_id}/approve` | 33 | admin | |
| `POST /admin/account-requests/{user_id}/reject` | 33 | admin | reason required |
| `POST /admin/account-requests/{user_id}/request-info` | 33 | admin | "Ask for more info" |
| `GET /admin/users` | - | admin | broader than account requests |
| `PATCH /admin/users/{user_id}` | - | admin | role/ward/status; cannot touch self |

---

## `GET /auth/options`

Populates the role selector's dependent dropdowns (gender, department, ward).

**Response 200**
```json
{
  "genders": ["male", "female", "other", "prefer_not_to_say"],
  "departments": [{ "id": "b7277dc0-...", "name": "Ward B - Medicine" }],
  "wards": [{ "id": "b7277dc0-...", "name": "Ward B - Medicine" }]
}
```

## `POST /auth/register`

Body is a discriminated union on `"role"`: `"patient" | "doctor" | "nurse"`.
`"admin"` is rejected (422) - admins are only created by `scripts/seed_auth.py`.

**Patient request**
```json
{
  "role": "patient",
  "full_name": "Ali Raza",
  "email": "ali.raza@example.com",
  "mobile_number": "0300 1234567",
  "date_of_birth": "1990-05-12",
  "gender": "male",
  "password": "Str0ng!Pass",
  "confirm_password": "Str0ng!Pass",
  "accepted_disclaimer": true
}
```

**Doctor request** (`department_id` is a ward id from `/auth/options`)
```json
{
  "role": "doctor",
  "full_name": "Dr. Ayesha Siddiqui",
  "email": "ayesha.siddiqui@salus-hospital.pk",
  "mobile_number": "+923001234570",
  "pmdc_number": "5120-PK",
  "department_id": "0dd0fab7-6104-4e90-9f9c-f9ab3ff2e98d",
  "password": "Str0ng!Pass",
  "confirm_password": "Str0ng!Pass",
  "accepted_terms": true
}
```

**Nurse request** (`staff_id` pattern `^[A-Z]{1,3}-\d{3,6}$`)
```json
{
  "role": "nurse",
  "full_name": "Hina Shah",
  "email": "hina.shah@salus-hospital.pk",
  "mobile_number": "+923001234572",
  "staff_id": "N-1904",
  "ward_id": "b7277dc0-a9f4-43b2-98d1-f346bdf6ee2b",
  "password": "Str0ng!Pass",
  "confirm_password": "Str0ng!Pass",
  "accepted_terms": true
}
```

**Response 201**
```json
{ "user_id": "...", "email": "ali.raza@example.com", "status": "pending_verification", "next": "verify_email", "resend_available_in": 60 }
```

**Errors:** `422 validation_error` (per-field), `409 email_taken`, `409 mobile_taken`,
`409 licence_taken`, `422 invalid_ward`.

## `POST /auth/verify-email`

```json
{ "email": "ali.raza@example.com", "code": "123456" }
```

**Response 200 (patient - auto sign-in)**
```json
{ "status": "active", "next": "patient_home", "access_token": "...", "refresh_token": "...", "token_type": "bearer", "expires_in": 900, "user": { "id": "...", "full_name": "Ali Raza", "email": "ali.raza@example.com", "role": "patient", "status": "active", "ward": null } }
```

**Response 200 (doctor/nurse - goes to review, no tokens)**
```json
{ "status": "pending_approval", "next": "account_under_review" }
```

**Errors:** `400 invalid_code`, `400 code_locked` (after 5 wrong attempts - request a new code).

## `POST /auth/resend-code`

```json
{ "email": "ali.raza@example.com" }
```
**Response 200** `{ "message": "If an account needs verification, a new code has been sent." }`
(always 200, even for an unknown email - no account enumeration)

**Errors:** `429 resend_too_soon` (`{"seconds_left": 42}`), `429 rate_limited` (>5/hour).

## `POST /auth/login`

```json
{ "email": "ali.raza@example.com", "password": "Str0ng!Pass", "remember_me": false }
```

**Response 200**
```json
{ "access_token": "...", "refresh_token": "...", "token_type": "bearer", "expires_in": 900, "user": { "id": "...", "full_name": "Ali Raza", "email": "ali.raza@example.com", "role": "patient", "status": "active", "ward": null } }
```

**Errors (no tokens issued):**
| Code | Status | When |
|---|---|---|
| `invalid_credentials` | 401 | wrong email or password (same message for both) |
| `account_locked` | 423 | 5 wrong passwords; `{"minutes_left": 15}` |
| `email_not_verified` | 403 | still `pending_verification`; a fresh code is emailed |
| `account_under_review` | 403 | `pending_approval` |
| `account_needs_info` | 403 | `needs_info`; `{"admin_message": "..."}` |
| `account_rejected` | 403 | `rejected`; `{"reason": "..."}` |
| `account_suspended` | 403 | `suspended` |

## `POST /auth/token`

Same logic as `/auth/login`, bound to `OAuth2PasswordRequestForm`
(`username`/`password` form fields) so Swagger's "Authorize" button works.

## `POST /auth/refresh`

```json
{ "refresh_token": "..." }
```
**Response 200:** a new `{access_token, refresh_token, ...}` pair; the old refresh
token is revoked (rotation). Reusing an already-rotated/revoked token revokes
**every** refresh token for that user (theft protection) and returns
`401 invalid_refresh_token`.

## `POST /auth/logout` / `POST /auth/logout-all`

`logout` revokes the one refresh token in the body. `logout-all` (Bearer
access token required) revokes every refresh token for the current user.
Both respond `200 { "message": "..." }`.

## `POST /auth/forgot-password`

```json
{ "email": "ali.raza@example.com" }
```
Always `200 { "message": "If an account exists, a reset link has been sent." }`.
If the account is active/pending, an email is sent with
`{FRONTEND_URL}/reset-password?token=...` (max 3/hour per email).

## `GET /auth/reset-password/validate?token=...`

`200` if the token is still usable, else `400 invalid_or_expired`.

## `POST /auth/reset-password`

```json
{ "token": "...", "new_password": "NewStr0ng!Pass", "confirm_new_password": "NewStr0ng!Pass" }
```
**Response 200:** password changed, every refresh token for the user revoked,
account unlocked. **Errors:** `400 invalid_or_expired`, `400 same_as_old`.

## `GET /users/me`

**Response 200**
```json
{ "id": "...", "full_name": "Ali Raza", "email": "ali.raza@example.com", "mobile_number": "+923001234567", "role": "patient", "status": "active", "email_verified_at": "2026-12-09T07:00:00+00:00", "ward": null }
```

## `PATCH /users/me`

```json
{ "full_name": "Ali A. Raza", "mobile_number": "+923009999999" }
```
**Errors:** `409 mobile_taken`.

## `POST /users/me/change-password`

```json
{ "current_password": "Str0ng!Pass", "new_password": "NewStr0ng!Pass", "confirm_new_password": "NewStr0ng!Pass" }
```
Revokes every refresh token (forces re-login on other devices).
**Errors:** `401 invalid_credentials` (wrong current password), `422 validation_error`
(weak/mismatched/same-as-current password).

## `GET /admin/account-requests`

Query params: `status` (`waiting` default | `approved` | `rejected`), `q`
(matches name/email/licence number), `page`, `page_size`.

**Response 200**
```json
{
  "items": [
    {
      "id": "...", "full_name": "Dr. Ayesha Siddiqui", "email": "ayesha.siddiqui@salus-hospital.pk",
      "role": "doctor", "ward": "ICU", "licence": "PMDC 5120-PK",
      "signed_up_at": "2026-12-09T06:00:00+00:00",
      "checks_passed": 4, "checks_total": 4, "checks_label": "4 of 4 checks passed",
      "status": "pending_approval"
    }
  ],
  "counts": { "waiting": 4, "approved": 2, "rejected": 0 },
  "total": 4, "page": 1, "page_size": 20
}
```
`checks_label` is `"Licence not found"` instead of the "N of M" count whenever
`licence_format` failed (see Bilal Ahmed in the demo seed).

## `GET /admin/account-requests/recent-decisions?hours=24`

```json
[{ "id": "...", "full_name": "Dr. Farhan Ali", "role": "doctor", "decision": "approved", "decided_at": "...", "decided_by": "Habib Ur Rahman" }]
```

## `GET /admin/account-requests/{user_id}`

```json
{
  "id": "...", "full_name": "Dr. Ayesha Siddiqui", "email": "...", "mobile_number": "...",
  "role": "doctor", "ward": "ICU", "ward_id": "...", "licence_type": "pmdc", "licence_number": "5120-PK",
  "status": "pending_approval", "signed_up_at": "...",
  "permissions": ["view_ward_patients", "act_on_alerts", "approve_treatment_plans", "approve_medicine_changes", "use_ai_assistant"],
  "checks": {
    "email_verified": { "passed": true, "at": "2026-12-09T06:05:00+00:00" },
    "licence_format": { "passed": true, "detail": "PMDC format valid" },
    "hospital_email_domain": { "passed": true, "domain": "salus-hospital.pk" },
    "no_duplicate": { "passed": true }
  },
  "checks_passed": 4, "checks_total": 4,
  "review_note": null, "rejection_reason": null, "info_request_message": null
}
```
**Errors:** `404 not_found`.

## `PATCH /admin/account-requests/{user_id}`

Corrects any mis-typed field before approving - `full_name`, `email`,
`mobile_number`, `licence_number`, `role`, `ward_id` (all optional).
Re-runs the automatic checks after applying changes.
**Errors:** `409 email_taken` / `mobile_taken` / `licence_taken`, `422 invalid_role` / `invalid_ward`.

## `POST /admin/account-requests/{user_id}/approve`

```json
{ "role": "doctor", "ward_id": "b7277dc0-...", "note": "Licence confirmed by phone." }
```
`role`/`ward_id`/`note` are all optional overrides. Sets status `active`, emails
the user, writes `admin.account_approved` to the audit log.

## `POST /admin/account-requests/{user_id}/reject`

```json
{ "reason": "Licence could not be confirmed.", "note": "Called PMDC, number not on file." }
```
`reason` is shown to the user (on their next sign-in attempt and by email).

## `POST /admin/account-requests/{user_id}/request-info`

```json
{ "message": "Please re-upload a clearer photo of your PMDC certificate." }
```
Sets status `needs_info`; the user sees this message on their next sign-in
attempt (`403 account_needs_info`) and by email. See "Design choice" below
for why there is no separate reply endpoint.

## `GET /admin/users` / `PATCH /admin/users/{user_id}`

Broader than the one-time approval flow - list/filter all users
(`role`, `status`, `q`) and change `role` / `ward_id` / `status` directly.
**Errors:** `400 cannot_modify_self` (an admin cannot suspend or demote their
own account), `404 not_found`, `422 invalid_role` / `invalid_status` / `invalid_ward`.

---

## Design choice: "Ask for more info" has no reply endpoint

The proposal prompt offered two options for screen 33's "Ask for more info"
action: a dedicated unauthenticated `PATCH /auth/account-info` endpoint, or
the simplest version where the admin follows up by email. We picked the
simplest version: `request-info` just sets `status=needs_info` and stores
the admin's message; the user sees it the moment they try to sign in
(`403 account_needs_info`) and by email, and replies to the admin by email.
The admin then calls `approve`/`reject` once satisfied. Adding a reply
endpoint would mean either accepting unauthenticated writes to a pending
account (a spoofing risk) or building a second verification step - not
justified for what is, in the current proposal, a rare manual-review path.
