# Module 10: Administrator Control Panel

All endpoints require the `admin` role. Account approval endpoints
(`/admin/account-requests/...`) are documented in `module09_auth.md`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/admin/overview?hours=24` | Accounts (active by role, awaiting approval, signed in, live connections), admitted patients, alerts raised / acknowledged / escalated / resolved and average time to acknowledge, readings and scores in the period, system health (database latency, readings per minute/hour, rejected readings, model in use and its run time, demo generator runs running) |
| GET | `/admin/settings` | Runtime settings with range, default, last change and who made it |
| PUT | `/admin/settings/{key}` | `{value}` - applies immediately, written to the audit log |
| GET | `/admin/audit-logs?action=&page=&page_size=` | Audit log, newest first; `action` filters by prefix (e.g. `alert`, `auth`) |
| GET | `/admin/users?role=&status=&q=` | All users |
| PATCH | `/admin/users/{id}` | `{role?, status?, ward_id?}` - an admin cannot suspend or demote themselves |

## Runtime settings

| Key | Meaning | Range | Default |
|---|---|---|---|
| `sepsis_alert_threshold` | Risk at or above which an alert is raised | 0.30-0.99 | 0.75 |
| `alert_repeat_minutes` | Quiet period after an alert is resolved | 0-1440 | 60 |
| `generator_default_speed` | Default speed of the demo generator | 1-600 | 240 |
