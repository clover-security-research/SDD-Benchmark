# Contract: Time Tracking HTTP API

Internal app API under `/api/workspaces/<slug>/time/...` (session auth); public API subset under `/api/v1/workspaces/<slug>/...` (API key). JSON. Standard Plane error shape `{"error": "...", "code": "..."}`. All endpoints return 404 when the instance flag `ENABLE_TIME_TRACKING` is off. **Privileged** = workspace admin or billing manager; privileged-only fields (`bill_rate`, `cost_rate`, `value`, `amount`, `cost`, `margin`) are absent for everyone else.

## Time entries
| Method | Path | Notes |
|---|---|---|
| GET | `projects/<pid>/work-items/<iid>/time-entries/` | list newest first + `totals {logged, estimate, remaining}` |
| POST | same | body `{duration \| duration_minutes, date, description?, is_billable?, user?}`; `user` ≠ self only for project admin. 400 `time_tracking_disabled`, `invalid_duration`, `description_too_long`, `date_in_future`; 423 `week_locked` |
| PATCH/DELETE | `.../time-entries/<id>/` | owner or project admin; 423 `week_locked` |
| Public API | `/api/v1/workspaces/<slug>/projects/<pid>/work-items/<iid>/time-entries/` | same rules/validation, `source=api` |

## Timer
| Method | Path | Notes |
|---|---|---|
| GET | `time/timer/` | current timer or `null` |
| POST | `time/timer/start/` | `{issue_id, project_id}`; stops/saves previous; response includes `stopped_entry?` |
| POST | `time/timer/stop/` | `{version}`; 409 `timer_changed`; returns draft entry values (≤1440, `needs_review` if capped) |

## Timesheets
| Method | Path | Notes |
|---|---|---|
| GET | `time/timesheets/<week_start>/` | own week only: rows, cells, status, `approver_preview` |
| PUT | `time/timesheets/<week_start>/cells/` | `{issue_id, date, minutes}` edits the `timesheet`-source entry |
| POST | `time/timesheets/<week_start>/rows/` | `{ref}` link/identifier/UUID → 404 `not_found` uniform |
| GET | `time/work-items/recent/` | 30-day accessible suggestions |
| POST | `time/timesheets/<week_start>/submit/` | allowed with 0 hours |
| POST | `time/timesheets/<week_start>/import/` | CSV; same resolver/rules |

## Approvals
| Method | Path | Notes |
|---|---|---|
| GET | `time/approvals/` | cards (total, billable, entries by project; hidden projects as `other_projects_minutes`), each with `content_version` |
| POST | `time/approvals/<id>/approve/` | `{content_version}`; 409 `week_changed`; 403/404 non-approver |
| POST | `time/approvals/<id>/reject/` | `{reason}` required |
| POST | `time/approvals/approve-selected/` | `{items:[{id, content_version}]}` → per-item `{id, result, code?}` |
| POST | `time/timesheets/<id>/reopen/` | workspace admin; 409 `in_sent_export` |
| GET | `time/timesheets/<id>/activity/` | no rate data |

## Rates (privileged only; otherwise 403)
`GET/POST time/rates/`, `PATCH/DELETE time/rates/<id>/`; `PATCH members/<id>/billing-manager/` (workspace admin only).

## Reports
| Method | Path | Notes |
|---|---|---|
| POST | `time/reports/run/` | `{report: utilization\|hours_by_project\|profitability\|custom, range, group_by, filters}` → `{columns, rows, totals, computed_at}`; money columns only when privileged |
| GET/POST/PATCH/DELETE | `time/reports/saved/` | list visible to all members; edit creator/admin |
| GET | `time/reports/saved/<id>/run/` | scoped to opener |

## Exports (privileged only)
`POST time/exports/` `{kind, period, client?|project?, persons?, format: csv|xero}` → `202 {id}`; `GET time/exports/` ; `GET time/exports/<id>/download/` → requester-only short-lived URL; `POST time/exports/<id>/mark-sent/`.

## Calendar
`GET/PUT/DELETE time/calendar/feed/` (response: `host`, `last_synced_at`, `status`, `error_excerpt?`, never the URL); `POST time/calendar/feed/sync/` (429 within 1 min); `GET time/calendar/suggestions/?week=`; `PATCH …/<id>/` assign work item; `POST …/<id>/convert/`. Error codes: `address_not_allowed`, `feed_unreachable`.

## Settings
`GET/PATCH workspaces/<slug>/time-settings/` (admin to write; includes `network_calendar_hosts`); project features: `client_name`, `billable_by_default` on existing project update endpoint (project admin).
