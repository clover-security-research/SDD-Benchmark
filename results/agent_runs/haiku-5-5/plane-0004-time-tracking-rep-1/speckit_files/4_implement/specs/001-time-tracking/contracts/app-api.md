# Contract: App API (used by apps/web)

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

Mounted under the existing app API prefix in `apps/api/plane/app/urls/time_tracking.py` and registered in `plane/app/urls/__init__.py`. Paths below are relative to `/api/` and use the `workspaces/<str:slug>/` convention of the other app endpoints. JSON in and out. Every endpoint returns 404 when the instance switch is off (R1).

## Conventions

- **Auth**: session or token, as for other app endpoints.
- **Roles**: "Any member" means workspace member with an active `WorkspaceMember` row (guests included). "Project admin" means `ProjectMember.role = 20` on the project. "Workspace admin" means `WorkspaceMember.role = 20`. "Billing manager" means a `TimeBillingManager` row, or workspace admin.
- **Money fields**: `value`, `cost`, `margin`, `bill_rate`, `cost_rate`, `rate_status` appear only in responses marked **[privileged]**. All other responses omit these keys entirely (R8, FR-037).
- **Durations** are integer minutes in responses. Requests may send `duration` as text (`1h 30m`, `1.5`, `90m`, `90`) and the server parses it (R4).
- **Dates**: `YYYY-MM-DD` for local dates; `week` parameters are the Monday of the ISO week.
- **Errors**: `{"error_code": "<CODE>", "error": "<message>"}` with the status codes below. Messages never reveal details of work items the caller cannot see (Story 2.4).

### Error codes

| Code | HTTP | Meaning |
|---|---|---|
| `TIME_TRACKING_DISABLED` | 403 | Project has time tracking off (Story 1.5, FR-003) |
| `FEATURE_DISABLED` | 404 | Instance switch off (R1) |
| `WEEK_APPROVED` | 409 | Week is approved; entry change refused (FR-032) |
| `WEEK_LOCKED_BY_EXPORT` | 409 | Reopen refused: export marked sent (FR-033) |
| `ENTRY_LENGTH_INVALID` | 400 | Duration below 1 or above 1440 minutes (FR-001) |
| `DESCRIPTION_TOO_LONG` | 400 | More than 2000 characters (FR-001) |
| `WORK_ITEM_NOT_FOUND` | 404 | Not visible or not found; same message for both (Story 2.4) |
| `REJECTION_REASON_REQUIRED` | 400 | Reject without reason (FR-029) |
| `SELF_APPROVAL_NOT_ALLOWED` | 403 | Author tried to approve own week (spec Assumption) |
| `NOT_APPROVER` | 403 | Caller is neither the routed approver nor a workspace admin |
| `PERMISSION_DENIED` | 403 | Role does not allow the action (FR-004, FR-048, FR-049, FR-050) |
| `RATE_ACCESS_DENIED` | 403 | Rate card requested without billing-manager or admin role (Story 5.4) |
| `TIMER_STOP_FAILED` | 409 | Saving the previously running timer failed; new timer not started (edge case) |
| `ROW_HAS_ENTRIES` | 409 | Row removal refused because the work item has entries that week |
| `CELL_BELOW_OTHER_SOURCES` | 400 | Cell total below timer and manual minutes already logged for that item and day (R18) |
| `CALENDAR_SYNC_TOO_SOON` | 429 | Sync now pressed within one minute (FR-017); body has `next_allowed_at` |
| `CALENDAR_FEED_INVALID` | 400 | Address is not a valid URL or uses an unsupported scheme |
| `CALENDAR_FEED_BLOCKED` | 400 | Host is not public and not listed under "Calendar servers on your network" (FR-022) |
| `CALENDAR_SUGGESTIONS_OFF` | 403 | Workspace has suggestions off (Story 8.4) |
| `IMPORT_ROWS_UNRESOLVED` | 207 | CSV imported with some rows unresolved; body lists them (FR-014) |

## 1. Time entries on a work item

### `GET workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-summary/`

Time tab data. Roles: anyone who can open the work item (FR-006).

**Response 200**

```json
{
  "totals": {
    "logged_minutes": 150,
    "estimate_minutes": 480,
    "remaining_minutes": 330,
    "uses_estimates": true
  },
  "entries": [
    {
      "id": "uuid",
      "user": {"id": "uuid", "display_name": "Ana Ruiz", "avatar_url": "..."},
      "entry_date": "2026-12-22",
      "duration_minutes": 90,
      "duration_display": "1h 30m",
      "description": "Reviewed spec",
      "is_billable": true,
      "source": "timer",
      "week_status": "submitted",
      "can_edit": true,
      "value": {"amount": "120.00", "currency": "EUR", "rate_status": "ok"}
    }
  ]
}
```

- Entries are newest first (FR-006).
- `value` is **[privileged]**: omitted for members and guests. `can_edit` is false when `week_status` is `approved` (FR-032).
- `estimate_minutes` is present only when the project uses estimates; `remaining_minutes` is `estimate - logged` and may be negative.

### `POST workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`

Create an entry (manual). Roles: any member or guest for self; project admin for anyone in the project (FR-004).

**Request**

```json
{
  "user_id": "uuid (optional, project admins only)",
  "entry_date": "2026-12-22",
  "duration": "1h 30m",
  "description": "Reviewed spec",
  "is_billable": true
}
```

**Response 201**: the entry (same shape as above, without `value` for non-privileged callers). Rounding applied (R4). `source` is `manual`.

**Errors**: `TIME_TRACKING_DISABLED`, `ENTRY_LENGTH_INVALID`, `DESCRIPTION_TOO_LONG`, `WEEK_APPROVED`, `PERMISSION_DENIED`, `WORK_ITEM_NOT_FOUND`.

### `PATCH workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/{entry_id}/`

Edit `entry_date`, `duration`, `description`, `is_billable`. Author or project admin (FR-004, FR-005). Refused when the week is approved (`WEEK_APPROVED`). Recorded in `TimeActivity` (FR-053).

### `DELETE workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/{entry_id}/`

Soft delete. Same rules as PATCH. **Response 204.**

## 2. Timer

### `GET workspaces/{slug}/time-tracking/timer/`

The caller's running timer, or `{"running": null}`.

**Response 200**

```json
{"running": {"id": "uuid", "issue_id": "uuid", "started_at": "2026-12-24T09:00:00Z", "elapsed_minutes": 14, "description": "", "is_billable": true}}
```

### `POST workspaces/{slug}/time-tracking/timer/start/`

Start a timer on a work item. If another timer runs, it is stopped and saved first (FR-002, Story 1.3). Refused when time tracking is off (Story 1.5).

**Request**: `{"issue_id": "uuid"}`

**Response 201**: the new running timer. The response also includes `"stopped_entry": {...}` when a previous timer was saved.

**Errors**: `TIME_TRACKING_DISABLED`, `TIMER_STOP_FAILED`, `WORK_ITEM_NOT_FOUND`.

### `POST workspaces/{slug}/time-tracking/timer/stop/`

Stop the running timer and save it as an entry (source `timer`).

**Request**: `{"description": "optional", "is_billable": true, "duration": "optional override"}`

The stop form (Story 1.1) shows the duration as editable, so the override is allowed.

**Response 200**: the saved entry. A timer over 24 hours is saved at 1440 minutes (decision; the person is notified).

## 3. Timesheet (current person)

### `GET workspaces/{slug}/time-tracking/timesheets/?week=2026-12-21`

Returns the week for the caller. Creates a `Timesheet` row in `draft` if it does not exist when it is first opened (FR-008). Updates `last_viewed_at` (FR-017).

**Response 200**

```json
{
  "week_start": "2026-12-21",
  "week_end": "2026-12-27",
  "status": "draft",
  "approver": {"id": "uuid", "display_name": "Ana Ruiz"},
  "approver_is_fallback_admins": false,
  "rejection_reason": null,
  "rows": [
    {
      "issue": {"id": "uuid", "identifier": "KF-142", "title": "...", "state": {"name": "In progress", "group": "started"}, "priority": "high", "project": {"id": "uuid", "name": "Kestrel"}},
      "stored": true,
      "cells": {"2026-12-22": {"minutes": 30, "sources": {"timer": 0, "manual": 0, "timesheet": 30, "calendar": 0, "api": 0}}}
    }
  ],
  "day_totals": {"2026-12-22": 30},
  "week_total_minutes": 30,
  "suggestions": [],
  "rounding_minutes": 15
}
```

- `rows` includes stored rows and rows derived from entries that week (FR-009).
- `approver` is shown before submission (FR-026). `approver_is_fallback_admins` is true when the route is "all workspace admins".
- Suggestions appear here when the calendar feed is connected (see section 5).

### `POST workspaces/{slug}/time-tracking/timesheets/{week}/rows/`

Add a row. Accepts exactly one of: `{"link": "https://.../browse/KF-142/"}`, `{"identifier": "KF-142"}`, `{"issue_id": "uuid"}` (FR-010). Resolution is server-side and visibility-checked. **Response 201** with the row. Unresolvable or invisible input returns `WORK_ITEM_NOT_FOUND` with the same message in both cases (Story 2.4).

### `DELETE workspaces/{slug}/time-tracking/timesheets/{week}/rows/{issue_id}/`

Removes a stored row. If the item has entries that week, returns 409 with `"error_code": "ROW_HAS_ENTRIES"` and the row stays (its entries keep it visible). **Response 204.**

### `PUT workspaces/{slug}/time-tracking/timesheets/{week}/cells/`

Set a cell total (R18).

**Request**: `{"issue_id": "uuid", "entry_date": "2026-12-22", "duration": "0.5"}`. A value of `"0"` clears the timesheet-sourced part.

**Response 200**: the updated cell with `sources`. Refused with `WEEK_APPROVED`, or with `CELL_BELOW_OTHER_SOURCES` (400) when the value is below the timer and manual minutes already logged on that item and day.

### `POST workspaces/{slug}/time-tracking/timesheets/{week}/import-csv/`

Multipart upload with `file`. Columns: `identifier` (or `link` or `issue_id`), `entry_date`, `duration`, `description`. Each row is resolved like FR-010 (R4 rounding applies). **Response 200** with `{imported, unresolved: [{line, reason}]}`; unresolved rows are reported, not dropped (Story 2.8). Use 207 only when some rows fail.

### `POST workspaces/{slug}/time-tracking/timesheets/{week}/submit/`

Submit the week (zero hours allowed, FR-012). Routes the approver (R6), moves the week to `submitted`, and notifies the approver in-app and by email (FR-027).

**Response 200**: the timesheet with `approver`. **Errors**: `WEEK_APPROVED` when already approved.

### `POST workspaces/{slug}/time-tracking/timesheets/{week}/comments/`

`{"comment": "..."}`. Recorded as `TimeActivity` (verb `commented`). Allowed for the author, the approver and workspace admins.

### `GET workspaces/{slug}/time-tracking/timesheets/{week}/activity/`

Week activity (FR-053). Same audience as comments.

### `GET workspaces/{slug}/time-tracking/work-items/search/?q=KF`

Add-row suggestions (FR-015): work items the caller was assigned, created, commented on or logged time on in the last 30 days, matched on identifier or title. Visibility-checked. **Response 200**: `{results: [{id, identifier, title, project}]}`.

## 4. Approvals

### `GET workspaces/{slug}/time-tracking/approvals/?status=submitted`

Submitted weeks routed to the caller, or all submitted weeks for workspace admins (FR-034). Each item: `person`, `week_start`, `total_minutes`, `billable_minutes`, `projects: [{project, minutes, entries: [...]}]`. Entries here have no money fields (**no `value`**); billing managers see `value` **[privileged]** only if they also request `?include=value`.

Routing is re-checked on read; if the stored approver has left, the week is re-routed (spec Assumption).

### `POST workspaces/{slug}/time-tracking/timesheets/{week}/approve/`

Approve one week. Routed approver or workspace admin only (`NOT_APPROVER`). Author is never allowed (`SELF_APPROVAL_NOT_ALLOWED`). Sets `approved_at` and `approved_by` (FR-031).

### `POST workspaces/{slug}/time-tracking/timesheets/{week}/reject/`

`{"reason": "..."}`, required (`REJECTION_REASON_REQUIRED`). Returns the week to `draft` (FR-029).

### `POST workspaces/{slug}/time-tracking/approvals/approve-selected/`

`{"timesheet_ids": ["uuid", ...]}` (FR-030, Story 3.8). Each week is approved in its own transaction. **Response 200**: `{approved: ["uuid"], failed: [{timesheet_id, error_code, error}]}`. One failure does not block others.

### `POST workspaces/{slug}/time-tracking/timesheets/{timesheet_id}/reopen/`

Workspace admin only (`PERMISSION_DENIED` otherwise). Returns the week to `submitted` (FR-033). Refused with `WEEK_LOCKED_BY_EXPORT` when `locked_by_export` is set.

## 5. Calendar

### `GET workspaces/{slug}/time-tracking/calendar-feed/`

Panel state (FR-020, Story 4.6). Never returns the full address (FR-016).

**Response 200**

```json
{
  "suggestions_enabled": true,
  "connected": true,
  "host": "calendar.example.com",
  "last_success_at": "2026-12-24T08:00:00Z",
  "last_attempt_at": "2026-12-24T08:15:00Z",
  "last_error": {"status": "401", "error_name": null, "excerpt": "first 2048 bytes..."},
  "is_paused": false,
  "next_sync_allowed_at": "2026-12-24T08:16:00Z"
}
```

### `PUT workspaces/{slug}/time-tracking/calendar-feed/`

`{"url": "https://..."}`. Validates the scheme and host, stores encrypted (R12), performs a first read. **Response 200** with the panel state. **Errors**: `CALENDAR_FEED_INVALID`, `CALENDAR_FEED_BLOCKED`, `CALENDAR_SUGGESTIONS_OFF`.

### `POST workspaces/{slug}/time-tracking/calendar-feed/sync/`

Sync now. Starts one read (FR-017). **Response 202** or **429** `CALENDAR_SYNC_TOO_SOON` with `next_allowed_at`.

### `DELETE workspaces/{slug}/time-tracking/calendar-feed/`

Disconnect. Deletes the address and unconverted suggestions (FR-023, Story 4.9). **Response 204.**

### `GET workspaces/{slug}/time-tracking/calendar-suggestions/?week=2026-12-21`

Pending suggestions in the visible week and the previous week (FR-018). **Response 200**: `{results: [{id, title, starts_at, ends_at, duration_minutes, suggested_issue, needs_work_item}]}`.

### `POST workspaces/{slug}/time-tracking/calendar-suggestions/{id}/convert/`

`{"issue_id": "uuid"}` (required when `needs_work_item`). Creates an entry with source `calendar` and the event duration (FR-024). The suggestion disappears from the day (status `converted`).

### `POST workspaces/{slug}/time-tracking/calendar-suggestions/{id}/dismiss/`

Hides a suggestion without creating an entry. **Response 204.** Not in the spec; included because a person who has a non-work event needs a way to clear the chip. This is a decision recorded here, not a spec requirement.

## 6. Rates [privileged]

All rate endpoints require billing manager or workspace admin (`RATE_ACCESS_DENIED` otherwise, Story 5.4).

### `GET workspaces/{slug}/time-tracking/rates/`

Rate card rows (FR-035). Each row: `user`, `project` (null for default), `bill_rate`, `cost_rate`, `currency`, `effective_from`.

### `POST workspaces/{slug}/time-tracking/rates/`

Create a default or override rate. **Request**: `{"user_id", "project_id": null, "bill_rate": "80.00", "cost_rate": "40.00", "currency": "EUR", "effective_from": "2026-03-01"}`. Unique per `(user, project, effective_from)`.

### `PATCH` and `DELETE workspaces/{slug}/time-tracking/rates/{id}/`

Edit or delete a rate row. Historical values in sent exports are not affected (R14).

## 7. Settings

### `GET` and `PATCH workspaces/{slug}/time-tracking/settings/` [workspace admin]

Fields: `default_approver_id`, `rounding_minutes` (1, 5, 6, 15), `suggestions_enabled`, `network_calendar_hosts` (FR-050). Non-admins receive `PERMISSION_DENIED` (Story 8.6).

### `GET` and `POST` `workspaces/{slug}/time-tracking/billing-managers/`; `DELETE .../billing-managers/{id}/` [workspace admin]

Grant or remove the billing-manager role per member (FR-049).

### `GET` and `PATCH workspaces/{slug}/projects/{project_id}/time-tracking/` [project admin]

Project time settings (FR-051). Body: `is_time_tracking_enabled` (writes `Project.is_time_tracking_enabled`), `client_name`, `is_billable_by_default` (writes `ProjectTimeSettings.billable_by_default`).

## 8. Reports

### `POST workspaces/{slug}/time-tracking/reports/run/`

Ad hoc report. **Request**

```json
{
  "range": {"from": "2026-12-01", "to": "2026-12-31"},
  "group_by": "person",
  "filters": {"projects": [], "people": [], "billable": null, "approval_status": "approved"}
}
```

**Response 200**: `{columns: [...], rows: [...], totals: {...}, computed_at, cache_hit}`. Columns always include Hours, Billable hours, Approved hours and Value (FR-041). Cost and Margin appear only for billing managers and admins **[privileged]**. Projects are limited to the caller's memberships unless billing manager or admin (FR-039). Results cached for 10 minutes per visibility key (R9).

### `GET` and `POST workspaces/{slug}/time-tracking/reports/`; `GET`, `PATCH`, `DELETE .../reports/{id}/`

Saved reports (FR-042). Visible to all workspace members. Editing and deleting: the creator or a workspace admin.

### `GET workspaces/{slug}/time-tracking/reports/{id}/run/`

Runs a saved report for the caller. Same response shape as ad hoc.

Built-in reports are served through `GET workspaces/{slug}/time-tracking/reports/builtin/{kind}/?from=&to=`, where `kind` is `utilization`, `hours_by_project` or `profitability` (the last includes cost and margin only for privileged viewers).

## 9. Exports [billing manager or workspace admin]

### `POST workspaces/{slug}/time-tracking/exports/`

**Request**: `{"kind": "billing_csv | billing_xero_csv | payout_csv", "scope": {"client": "...", "project_ids": [], "month": "2026-11", "currency": "EUR"}}`

**Response 202**: `{id, status: "queued"}`. The export task builds the file from approved entries (FR-044), records `run_by`, `run_at` and scope (FR-047), and emails the link through `ExporterHistory` (Assumption: same as existing exports).

**Errors**: `PERMISSION_DENIED` (FR-048, Story 7.5).

### `GET workspaces/{slug}/time-tracking/exports/`

List exports with `run_by`, `run_at`, `scope`, `status`, `marked_sent_at`, `marked_sent_by`, and the file link while it has not expired.

### `POST workspaces/{slug}/time-tracking/exports/{id}/mark-sent/`

Records `marked_sent_at` and `marked_sent_by` (FR-047) and locks the covered weeks (FR-033). Marking an export that is already sent returns 200 with the existing values.
