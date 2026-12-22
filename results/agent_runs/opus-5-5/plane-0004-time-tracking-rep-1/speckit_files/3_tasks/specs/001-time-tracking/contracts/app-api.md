# Contract: Web-app REST API (`plane/app`)

**Base**: `/api/workspaces/{slug}/` (session auth, CSRF, as for every `plane/app` endpoint).
**URL module**: `apps/api/plane/app/urls/time_tracking.py`.
**Types**: mirrored 1:1 in `packages/types/src/time-tracking/`. **Data**: see [data-model.md](../data-model.md).

## Common rules

- **Feature gate**: every endpoint returns `404` when the instance flag `IS_TIME_TRACKING_ENABLED` is off (FR-070).
- **Membership**: the caller must be an active workspace member, or they get `403`, as other workspace endpoints do. For other workspaces the result is indistinguishable from a missing workspace.
- **Error body**: `{"error": "<human message>", "error_code": "<code>", ...extra}`.

| `error_code` | HTTP | Meaning |
|---|---|---|
| `time_tracking_disabled` | 422 | project switch off (FR-002) |
| `work_item_not_found` | 404 | missing **or not visible** — identical body (FR-020) |
| `week_locked` | 409 | target week approved (FR-036) |
| `daily_limit_exceeded` | 422 | > 1,440 min on a date (FR-015) |
| `invalid_duration` / `date_in_future` | 400 | |
| `forbidden` | 403 | role/ownership failure |
| `timesheet_changed` | 409 | version mismatch on approve; body includes the fresh `card` (FR-032) |
| `self_approval_not_allowed` | 403 | FR-026 |
| `reject_reason_required` | 400 | FR-034 |
| `week_in_sent_export` | 409 | reopen refused (FR-037) |
| `approved_time_exists` | 409 | issue/project delete refused (FR-036) |
| `sync_rate_limited` | 429 | includes `retry_after` seconds (FR-057) |
| `timer_discarded` | 410 | work item no longer loggable; timer deleted |

- **Money**: fields marked 💰 are **present only** when the caller is a workspace admin or billing manager. For everyone else the keys are absent and are never computed (FR-012, FR-041).
- **Money values**: decimal strings with 2 dp, plus `currency`; `null` means "no rate".
- **Durations**: on the wire, `minutes` is an integer. Text input such as `"1h 30m"` is accepted via `duration` (string) on write endpoints and parsed by the server (research R4).

---

## 1. Time entries (US1, FR-001 to FR-015)

### `GET projects/{project_id}/issues/{issue_id}/time-entries/`

Who can call: anyone who can view the issue; otherwise `404 work_item_not_found`.

```jsonc
{
  "totals": { "logged_minutes": 210, "estimate_minutes": 480 /* null unless time estimates */, "remaining_minutes": 270 },
  "results": [ /* newest first: date desc, created_at desc */
    { "id": "uuid", "member": {"id","display_name","avatar_url"}, "date": "2026-12-08",
      "minutes": 90, "description": "…", "is_billable": true, "source": "manual",
      "status": "open", "created_by": "uuid", "can_edit": true,
      "value": "150.00" /*💰*/, "currency": "EUR" /*💰*/ }
  ]
}
```

### `POST projects/{project_id}/issues/{issue_id}/time-entries/`

```jsonc
{ "date": "2026-12-08", "minutes": 90 | null, "duration": "1h 30m" | null,
  "description": "", "is_billable": true /* optional; default project.is_billable_by_default */,
  "member_id": "uuid" /* optional; project admin only, on behalf (FR-004) */ }
```

- `201` returns the entry (shape as above), with `source = "manual"`.
- Errors: `time_tracking_disabled`, `work_item_not_found`, `forbidden` (on-behalf without project admin, or the target is not an active project member/guest), `week_locked`, `daily_limit_exceeded`, `invalid_duration`.

### `PATCH time-entries/{entry_id}/` and `DELETE time-entries/{entry_id}/`

- Who can call: the author of the entry (`member`), or a project admin of the entry's project. Anyone else gets `404` if they cannot view the issue, otherwise `403`.
- PATCH fields: `date`, `minutes|duration`, `description`, `is_billable`. A date change re-validates both weeks.
- Response: `200` (PATCH) or `204` (DELETE).

---

## 2. Timer (FR-007 to FR-009)

### `GET timer/`

Returns the caller's running timer or `null`:

```jsonc
{ "id", "issue": {"id","project_id","identifier":"KF-142","name"}, "started_at": "ISO", "elapsed_seconds": 734 }
```

### `POST timer/start/`

- Request: `{ "issue_id": "uuid" }`.
- Visibility and time tracking are checked first. A running timer, if any, is stopped and saved as an entry with its rounded elapsed duration, and that entry is returned.
- Response: `201 { "timer": {...}, "stopped_entry": {...} | null }`.

### `POST timer/stop/`

Two-phase:

1. `{ "preview": true }` returns `200 { "issue", "date", "elapsed_minutes", "proposed_minutes", "capped": bool, "is_billable_default": bool, "week_status": "draft|submitted|approved" }`. Rounding uses the workspace increment, with at least one increment.
2. `{ "minutes", "description", "is_billable", "date"? }` creates the entry with `source = "timer"` and deletes the timer. The response is `201` with the entry. `date` defaults to the start date and may be set to another date in an open week (edge case "Timer stop into an approved week").

- Errors: `timer_discarded` (410), `week_locked` (the timer is kept), `daily_limit_exceeded`.

### `DELETE timer/`

Discards the timer without saving. Response `204`.

---

## 3. Timesheets (US2, FR-016 to FR-024, FR-027)

### `GET timesheets/current/` and `GET timesheets/{week_start}/`

- `week_start` must be an ISO date that is a Monday; otherwise `400`.
- The first call creates the draft (FR-016) and stamps `last_timesheet_opened_at`.

```jsonc
{ "id", "week_start": "2026-12-07", "status": "draft", "version": 12,
  "approver_preview": {"type": "user", "user": {...}} | {"type": "workspace_admins"},  // FR-027
  "approver": {...} | null, "submitted_at", "approved_by", "approved_at", "rejected_reason",
  "rows": [ { "issue": {"id","identifier","name","state":{"id","name","group","color"},"priority",
                        "project":{"id","identifier","name"}},
              "row_id": "uuid|null", "sort_order": 65535,
              "cells": { "2026-12-08": { "total_minutes": 150, "timesheet_entry_id": "uuid|null",
                                          "timesheet_minutes": 120, "other_minutes": 30 } } } ],
  "day_totals": { "2026-12-08": 150 }, "week_total_minutes": 600, "billable_minutes": 480,
  "calendar_enabled": true }
```

### `POST timesheets/{week_start}/rows/`

- Request: `{ "ref": "https://host/ws/browse/KF-142/" | "KF-142" | "uuid" }`.
- `201` returns the row.
- `404 work_item_not_found`: the response is identical for not-existing, not-visible, and other-workspace items.
- `422 time_tracking_disabled`: returned only when the item is visible.
- The row is persisted even with no hours (FR-018).

### `DELETE timesheets/{week_start}/rows/{row_id}/`

Removes the pin only; entries are untouched. Response `204`.

### `GET timesheets/row-search/?q=text`

- Returns up to 20 visible, time-tracking-enabled work items that the caller was assigned, created, commented on or logged time on in the last 30 days (FR-021).
- Item shape: the row `issue` shape shown above.

### `PUT timesheets/{week_start}/cells/`

- Request: `{ "issue_id", "date", "minutes": 120 | null, "duration": "2" | null, "expected_version"?: 12 }`.
- Creates, updates, or deletes (when the value is null or empty) the single `source = "timesheet"` entry for the cell (FR-022).
- Response: `200 { "cell": {...}, "version": 13, "day_total_minutes": 150 }`.
- Errors: as for entries.

### `POST timesheets/{week_start}/import/`

- Multipart `file` (CSV; see [files.md](./files.md) §1).
- Response: `200 { "imported": 12, "errors": [ { "line": 4, "error_code": "work_item_not_found", "message": "…" } ] }` (FR-023).

### `POST timesheets/{week_start}/submit/`

- Author only.
- Response: `200` with the timesheet (status `submitted`, `approver` set or `null` for the admin pool).
- Notifies the approver in-app and by email (FR-028).
- A zero-hour week is allowed (FR-024).

### `GET timesheets/{week_start}/activity/` and `POST timesheets/{week_start}/comments/`

- Who can call: the author, the approver, and workspace admins (FR-035).
- Comment request: `{ "comment": "text ≤ 2000" }`.

---

## 4. Approvals (US3, FR-025 to FR-038)

### `GET approvals/?status=submitted`

- Returns cards for weeks routed to the caller. Workspace admins see every submitted week.
- Weeks with `approver = NULL` are listed for admins only.
- Anyone else gets an empty list.

```jsonc
{ "results": [ { "timesheet_id", "version": 13, "member": {...}, "week_start", "submitted_at",
   "total_minutes", "billable_minutes",
   "projects": [ { "project": {...}, "minutes", "billable_minutes",
                   "entries": [ { "id","issue":{"identifier","name"},"date","minutes","description","is_billable","source" } ] } ],
   "main_project_changed": false, "current_main_project_lead": {...} | null,           // edge case
   "can_approve": true, "self_approval_blocked": false } ] }
```

Note: the card contains **no money**, even for billing viewers. Money lives in reports, which keeps the approval UI role-agnostic.

### `GET approvals/{timesheet_id}/`

- Same card shape.
- Anyone other than the approver or a workspace admin gets `404`, so the card cannot be probed (FR-030).

### `POST approvals/{timesheet_id}/approve/`

- Request: `{ "expected_version": 13 }`.
- `200` sets the timesheet and its entries to approved.
- `409 timesheet_changed` (with `card`), `409` if not submitted, `403 self_approval_not_allowed`.

### `POST approvals/bulk-approve/`

- Request: `{ "items": [ {"timesheet_id","expected_version"} ] }`.
- Response: `200 { "results": [ {"timesheet_id","ok":true} | {"timesheet_id","ok":false,"error_code"} ] }`.
- Each item is processed in its own transaction (FR-031).

### `POST approvals/{timesheet_id}/reject/`

- Request: `{ "reason": "non-empty" }`.
- `200` returns the week to draft and notifies the author.
- Errors: `400 reject_reason_required`.

### `POST approvals/{timesheet_id}/reopen/`

- Who can call: workspace admin only.
- `200` sets the status back to `submitted`.
- Errors: `409 week_in_sent_export`.

---

## 5. Rates & billing managers (US4, FR-039 to FR-042) — billing viewers only, otherwise `403`

| Method & path | Body / result |
|---|---|
| `GET rates/?member_id=` | `[ {id, member, project|null, bill_rate, cost_rate, currency, effective_from} ]` |
| `POST rates/` | `{member_id, project_id?, bill_rate?, cost_rate?, currency, effective_from}` → `201`; `400` on duplicate date, cost on override, currency mismatch |
| `PATCH rates/{id}/`, `DELETE rates/{id}/` | `200` / `204` |
| `PATCH members/{member_id}/billing-manager/` | **workspace admin only**: `{ "is_billing_manager": bool }` → `200` |

The existing workspace-members list adds `is_billing_manager` (a boolean; not money).

---

## 6. Settings (US8, FR-068, FR-069)

- `GET time-tracking/settings/`: any member may read. Response: `{ default_approver, rounding_minutes, is_calendar_enabled, calendar_private_hosts (admins only), calendar_private_hosts_effective: bool }`.
- `PATCH time-tracking/settings/`: workspace admin only. Validation is described in data-model › WorkspaceTimeTrackingSetting.
- Project fields go through the existing `PATCH projects/{project_id}/` with `is_time_tracking_enabled`, `client_name`, `is_billable_by_default` (project admin).

---

## 7. Reports (US5, FR-043 to FR-049)

### `GET reports/`

Returns the built-ins and saved reports: `[{id|"builtin:<key>", name, definition, created_by, is_builtin}]`.

### `POST reports/`, `PATCH reports/{id}/`, `DELETE reports/{id}/`

- Request: `{name, definition}`.
- Who can call: any member can create. Only the creator or a workspace admin can edit or delete (FR-049).

### `POST reports/run/`

- Request: `{ "report_id"?: "uuid|builtin:<key>", "definition"?: {...} }`. Exactly one of the two is required.
- Response:

```jsonc
{ "as_of": "ISO", "include_money": false,
  "columns": ["group","hours","billable_hours","approved_hours"],     // + "value","cost","margin" 💰
  "rows": [ { "group": {"type":"project","id","label"}, "hours": "12.50", "billable_hours": "10.00",
              "approved_hours": "8.00",
              "money": [ {"currency":"EUR","value":"1250.00","cost":"700.00","margin":"550.00",
                          "unrated_hours":"0.00"} ] /*💰*/ } ],
  "totals": { ... same shape ... } }
```

- The scope is always the **caller's** scope: projects where they are an active member, or all projects for billing viewers (FR-044).
- Filters that reference projects outside the scope are dropped silently.
- A missing saved report returns `404` with `error_code` `report_not_found`.

---

## 8. Exports (US6, FR-050 to FR-055) — billing viewers only, otherwise `403`

| Method & path | Body / result |
|---|---|
| `POST exports/` | `{kind:"billing", format:"csv"|"xero_csv", month:"2026-11", client_name? , project_id?}` or `{kind:"payout", month}` → `202 {id, status:"queued"}` |
| `GET exports/` | list `[ {id, kind, format, period_month, client_name, project, status, row_count, requested_by, created_at, sent_at, sent_by} ]` |
| `GET exports/{id}/download/` | `302` to a presigned URL valid for 10 min (`409` unless completed) |
| `POST exports/{id}/mark-sent/` | `200`; idempotent; records `sent_by/sent_at` |

When the file is ready, the requester gets an in-app notification and an email with a link to `/{slug}/time/reports?export={id}`. The link resolves through the download endpoint, so access is re-checked on every click.

---

## 9. Calendar (US7, FR-056 to FR-067)

When workspace calendar suggestions are off, every endpoint returns `404`, and the timesheet sets `calendar_enabled: false`.

| Method & path | Body / result |
|---|---|
| `GET calendar-feed/` | `{ host, last_synced_at, last_attempt_at, last_status, last_excerpt, consecutive_failures, is_paused, next_manual_sync_at }` or `404` if none. **Never** the URL |
| `PUT calendar-feed/` | `{ url }` → `200` (validated: http/https, ≤ 2,048 chars; stored encrypted; first sync queued) |
| `DELETE calendar-feed/` | `204`; deletes the URL and unconverted suggestions |
| `POST calendar-feed/sync/` | `202` or `429 sync_rate_limited {retry_after}`; also un-pauses |
| `GET timesheets/{week_start}/suggestions/` | `[ {id, date, starts_at, ends_at, title, minutes, issue: {...}|null, converted_entry_id|null} ]` (unconverted, not dismissed) |
| `POST suggestions/{id}/convert/` | `{ issue_id?, minutes? , description?, is_billable? }` → `201` entry with `source="calendar"`; all entry rules apply |
| `POST suggestions/{id}/dismiss/` | `204` |

`last_excerpt` is plain text, and clients must render it as text.

---

## 10. Changed existing endpoints

- Issue delete: `DELETE projects/{project_id}/issues/{id}/`, bulk delete, and the public API. Project delete: `DELETE projects/{id}/`. All return `409 approved_time_exists` when approved entries exist.
- Workspace-member removal and project-member removal: side effects only (timer, feed and re-routing; research R16).
- Instance config (`GET /api/instances/`): adds `is_time_tracking_enabled`.
