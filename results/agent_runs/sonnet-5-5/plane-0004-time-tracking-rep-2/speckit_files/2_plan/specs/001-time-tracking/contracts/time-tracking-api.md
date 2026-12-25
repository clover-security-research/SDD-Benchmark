# Contract: Time Tracking HTTP API

Internal base: `/api/workspaces/{slug}/…` (session auth). Public base: `/api/v1/workspaces/{slug}/…` (API key). JSON. Errors: `{"error": "<message>", "code": "<code>"}`.
Codes: `time_tracking_disabled`, `week_locked`, `week_changed`, `not_found` (neutral), `rate_missing`, `validation_error`, `forbidden`.
**Rate privacy**: fields marked 🔒 appear only for billing managers / workspace admins; they are absent (not null) otherwise.

## Work item time (member/guest; admin may pass `user`)
| Method & path | Purpose |
|---|---|
| `GET projects/{pid}/issues/{iid}/time-entries/` | list newest first; summary `{logged, estimate, remaining}`; guests: own entries only; 🔒 `value` per entry |
| `POST …/time-entries/` | `{minutes\|duration, date, description, is_billable, user?}` → 201 |
| `PATCH/DELETE …/time-entries/{id}/` | author or project admin; 403 `week_locked` if approved |
| `GET/POST/DELETE timer/` | current timer · start `{issue}` (stops prior) · stop `{}` → returns draft form values `{minutes, date}`; `POST timer/save/` creates entry |

## Timesheet
| | |
|---|---|
| `GET timesheets/?week=YYYY-MM-DD` | get-or-create own week: rows, cells (minutes by date), status, approver preview, `revision`, calendar suggestions |
| `POST timesheets/{id}/rows/` | `{query}` (link/identifier/UUID) or `{issue}`; neutral 404 `not_found` |
| `DELETE timesheets/{id}/rows/{rid}/` | 409 `row_has_hours` if hours exist |
| `PUT timesheets/{id}/cells/` | `{issue, date, minutes}` upsert/delete the single timesheet entry |
| `GET timesheets/{id}/routing/` | `{approver: {id,name}\|null, any_admin: bool}` |
| `POST timesheets/{id}/submit/` | zero-hour allowed |
| `POST timesheets/import/` | multipart CSV → `{created, errors:[{line, reason}]}` |
| `GET work-items/search/?q=` | recent items (30 days) for row picker |

## Approvals
| | |
|---|---|
| `GET approvals/?status=submitted` | cards: person, total/billable hours, entries grouped by project; non-member projects as totals only; `revision` |
| `POST timesheets/{id}/approve/` | `{revision}` → 409 `week_changed` on mismatch |
| `POST timesheets/{id}/reject/` | `{reason}` required |
| `POST approvals/bulk-approve/` | `{items:[{id,revision}]}` → `{approved:[…], failed:[{id, code, message}]}` |
| `POST timesheets/{id}/reopen/` | workspace admin; 403/409 if in sent export |
| `GET timesheets/{id}/activity/` | no rates |

## Rates & settings
| | |
|---|---|
| `GET/POST/PATCH/DELETE time/rates/` 🔒 | privileged only (403 otherwise) |
| `GET/PATCH time/settings/` | admin write; `{default_approver, rounding_minutes, calendar_enabled, network_calendar_hosts}` — hosts admin-only |
| `PATCH members/{id}/` `{is_billing_manager}` | admin only |
| project settings | `client_name`, `is_billable_by_default`, `is_time_tracking_enabled` |

## Reports & exports
| | |
|---|---|
| `GET time/reports/{builtin}/` or `POST time/reports/run/` | `{range, group_by, filters}` → rows `{key, hours, billable_hours, approved_hours, 🔒value, 🔒cost, 🔒margin}`; `profitability` and per-person value are 403 for non-privileged; response `generated_at` |
| `GET/POST/DELETE time/reports/saved/` | share link = saved id |
| `POST time/exports/` 🔒 | `{kind, month, scope, format}` → 202; 422 `rate_missing` with entry list |
| `GET time/exports/{id}/` 🔒 | status + file links per currency |
| `POST time/exports/{id}/sent/` 🔒 | records sender and time |

## Calendar
| | |
|---|---|
| `GET time/calendar/feed/` | `{host, status, last_synced_at, error:{status, excerpt?, reason}}` — never the URL |
| `PUT time/calendar/feed/` `{url}` | validates destination; 400 generic reason if refused |
| `DELETE time/calendar/feed/` | removes URL + suggestions |
| `POST time/calendar/feed/sync/` | 429 if < 60 s since last |
| `POST time/calendar/suggestions/{id}/convert/` | `{issue?, minutes?}` → entry |

## Public API (v1)
`GET/POST/PATCH/DELETE …/work-items/{id}/time-entries/` — same rules, `source='api'`, same refusal codes, hours-only unless token owner privileged.
