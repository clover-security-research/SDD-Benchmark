# Contract: Web Application API (`/api/…`)

**Feature**: `001-time-tracking` | Session-authenticated routes used by `apps/web`, registered in `apps/api/plane/app/urls/time_tracking.py`.

Prefix for every route below: `/api/workspaces/<slug>/`. `<week>` is a Monday in `YYYY-MM-DD`; any other date is normalised to its Monday.

## Rules common to every route

1. **Feature gate**: when the instance switch is off, every route answers `404 {"code": "time_tracking_unavailable"}` (FR-061).
2. **Membership**: the caller must be an active member of the workspace; otherwise `403`.
3. **Work-item access**: any work item named by id, identifier or link is resolved for the caller by the single resolver. A work item that does not exist, is in another workspace or project the caller is not in, or is hidden from the caller as a guest, yields `404 {"code": "work_item_not_found"}` with no other content (FR-017). `time_tracking_disabled` is returned only for work items the caller can open.
4. **System-set fields**: `origin`, `is_approved`, `timesheet`, `week_start`, `created_by` and `version` are never accepted in a request body; unknown or read-only keys are rejected with `400 {"code": "unknown_field"}` rather than ignored.
5. **Money**: the fields `value`, `bill_rate`, `cost_rate`, `cost`, `margin`, `amount`, `currency`, `unpriced` and the `money` blocks shown below are present only when the caller is a workspace admin or billing manager at the time of the request. For everyone else the keys are absent (FR-040).
6. **Durations** are accepted as `duration` (string: `1h 30m`, `1.5`, `90m`) or `duration_minutes` (integer) and always returned as `duration_minutes`.
7. **Errors** use `{"code": "<machine_code>", "error": "<message>", ...}`.

### Error codes

| HTTP | `code` | Meaning |
|------|--------|---------|
| 404 | `time_tracking_unavailable` | Instance switch off |
| 404 | `work_item_not_found` | Missing or not visible to the caller (indistinguishable) |
| 403 | `time_tracking_disabled` | Project switch off (FR-003) |
| 403 | `not_allowed_for_other_person` | Acting for another person without the right (FR-005) |
| 403 | `own_timesheet` | Approve, reject or reopen on the caller's own week (FR-024) |
| 403 | `billing_permission_required` | Rate card, exports, monetary reports |
| 409 | `timesheet_approved` | Change to an approved week (FR-031); body names the week |
| 409 | `timesheet_changed` | Approval with a stale `version`; body carries the current week (FR-030) |
| 409 | `timesheet_not_submitted` / `timesheet_not_draft` / `timesheet_not_approved` | Wrong state for the action |
| 409 | `week_in_sent_export` | Reopen refused (FR-035) |
| 409 | `approved_time_exists` | Work-item or project deletion refused (FR-036); body has `approved_entries` count |
| 400 | `invalid_duration`, `duration_out_of_range`, `day_limit_exceeded`, `date_in_future`, `description_too_long` | Entry validation |
| 400 | `below_logged_time` | Grid total lower than timer and manual entries; body has `entry_ids` |
| 400 | `feed_address_not_allowed` | Calendar address refused, generic (FR-052) |
| 429 | `sync_rate_limited` | Sync now more than once a minute |

## Time entries on a work item

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `projects/<project_id>/issues/<issue_id>/time-entries/` | Anyone who can open the work item | Totals and entries, newest first, paginated |
| POST | same | Same, with project time tracking on | Create a manual entry |
| PATCH | `projects/<project_id>/issues/<issue_id>/time-entries/<entry_id>/` | Entry's person, or project admin | Change date, duration, description, billable, work item (`issue_id`) |
| DELETE | same | Same | Delete |

GET response:

```json
{
  "totals": { "logged_minutes": 540, "estimate_minutes": 600, "remaining_minutes": 60 },
  "results": [
    {
      "id": "uuid", "issue_id": "uuid", "project_id": "uuid",
      "user_id": "uuid", "date": "2026-12-21", "duration_minutes": 90,
      "description": "Review", "is_billable": true, "origin": "manual",
      "is_approved": false, "created_by_id": "uuid", "created_at": "…",
      "value": { "amount": "150.00", "currency": "EUR" }
    }
  ],
  "next_cursor": "…"
}
```

`estimate_minutes` and `remaining_minutes` are present only when the project uses time estimates. `value` is present only for money viewers; an entry with no applicable rate has `"value": null, "unpriced": true` for them.

POST / PATCH body: `{ "date", "duration" | "duration_minutes", "description"?, "is_billable"?, "user_id"? }`. `user_id` other than the caller requires the project-admin right.

Own entries on a work item the caller can no longer open, or in a project whose switch was turned off later:

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| PATCH | `time-tracking/entries/<entry_id>/` | The entry's person | Lower the duration, change description or billable flag. Raising the duration, changing the date or the work item needs current access and the switch on. |
| DELETE | `time-tracking/entries/<entry_id>/` | The entry's person | Delete |

Both answer `404` for an entry that is not the caller's own, and `409 timesheet_approved` for an approved week. The response contains the entry without any work-item detail.

## Timer

| Method | Path | Purpose |
|--------|------|---------|
| GET | `time-tracking/timer/` | The caller's timer or `null`. Work-item identifier and title are included only while the caller can open it. |
| POST | `time-tracking/timer/start/` | Body `{ "issue_id" }`. Replaces any running timer; response `{ "timer": {…}, "previous": { "outcome": "saved" \| "discarded", "reason"?, "entry_id"? } \| null }` |
| POST | `time-tracking/timer/stop/` | Freezes the timer; returns `{ "measured_minutes" }`. `404 {"code":"no_running_timer"}` if none is running. |
| POST | `time-tracking/timer/save/` | Body `{ "duration"?, "description"?, "is_billable"? }`; creates the entry with origin `timer`, removes the timer. Entry rules apply; on refusal the timer is kept unless the reason is lost access or tracking turned off, in which case it is discarded and the response says so. |
| DELETE | `time-tracking/timer/` | Discard |

## My timesheet

All routes act on the caller's own timesheet; there is no person or timesheet id in the path or body.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `time-tracking/timesheets/<week>/` | Week, rows, cells, entries, expected approver, activity summary. Creates the week on first open. |
| POST | `time-tracking/timesheets/<week>/rows/` | Body `{ "reference" }` (link, identifier or id). `201` row, `404 work_item_not_found`, or `403 time_tracking_disabled`. |
| DELETE | `time-tracking/timesheets/<week>/rows/<row_id>/` | Remove a row that has no hours |
| PUT | `time-tracking/timesheets/<week>/cells/` | Body `{ "issue_id", "date", "duration" }`: sets the day's total for a work item that is a row of this week |
| POST | `time-tracking/timesheets/<week>/import/` | Multipart CSV (1 MB, 500 lines). Response `{ "results": [ { "line": 2, "status": "imported" \| "failed", "code"? } ] }` |
| POST | `time-tracking/timesheets/<week>/submit/` | Draft to submitted |
| GET | `time-tracking/work-items/search/?q=` | Recent work items the caller can open in projects with time tracking on (FR-018), at most 20 |

Timesheet response (abridged):

```json
{
  "id": "uuid", "week_start": "2026-12-21", "status": "submitted", "version": 14,
  "changed_after_submission": true,
  "goes_to": { "kind": "project_lead", "user": { "id": "uuid", "display_name": "Ana Ruiz" } },
  "rows": [
    {
      "id": "uuid", "is_accessible": true,
      "work_item": { "id": "uuid", "identifier": "KF-142", "name": "…", "state_id": "uuid", "priority": "high", "project_id": "uuid" },
      "cells": { "2026-12-21": { "total_minutes": 120, "timesheet_minutes": 30, "other_entry_ids": ["uuid"] } }
    },
    { "id": "uuid", "is_accessible": false, "work_item": null, "cells": { "2026-12-22": { "total_minutes": 60 } } }
  ],
  "totals": { "minutes": 180, "billable_minutes": 120 },
  "rejection_reason": ""
}
```

`goes_to.kind` is `project_lead`, `default_approver` or `workspace_admins` (no `user` for the last).

## Approvals

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `time-tracking/approvals/` | Any member | Submitted weeks routed to the caller; all submitted weeks for workspace admins. The caller's own weeks are never listed. |
| GET | `time-tracking/approvals/<timesheet_id>/` | Approver or workspace admin | Week card with `version`, totals and entries grouped by project |
| POST | `time-tracking/approvals/<timesheet_id>/approve/` | Approver or workspace admin, not the owner | Body `{ "version" }` |
| POST | `time-tracking/approvals/<timesheet_id>/reject/` | Same | Body `{ "reason" }` (required, at most 2,000 characters) |
| POST | `time-tracking/approvals/bulk-approve/` | Same, per week | Body `{ "items": [ { "id", "version" } ] }` (at most 100). Response `{ "results": [ { "id", "status": "approved" \| "refused", "code"? } ] }`; each week is its own transaction. |
| POST | `time-tracking/approvals/<timesheet_id>/reopen/` | Workspace admin, not the owner | Approved to submitted |
| GET, POST | `time-tracking/timesheets/by-id/<timesheet_id>/comments/` | Owner, approver, workspace admins | Plain-text comments |
| GET | `time-tracking/timesheets/by-id/<timesheet_id>/activity/` | Same | Week activity |

A timesheet id the caller is not entitled to (not owner, approver or workspace admin) answers `404`.

Card project groups: for a project where the viewer can open the work items, entries carry work-item identifier, title and description; otherwise the group is `{ "project": { "id", "name" }, "minutes", "billable_minutes", "restricted": true }` with no entries (FR-033). No monetary field appears in approvals for anyone.

## Rates and billing managers

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET, POST | `time-tracking/rates/` | Billing manager or workspace admin | List (filter by person, project), create |
| PATCH, DELETE | `time-tracking/rates/<rate_id>/` | Same | Change, delete; each change audited |
| GET | `time-tracking/billing-managers/` | Workspace admin | Members holding the permission |
| PUT, DELETE | `time-tracking/billing-managers/<user_id>/` | Workspace admin only | Grant, revoke; audited (FR-039) |
| GET | `time-tracking/me/` | Any member | `{ "can_view_money": bool, "is_workspace_admin": bool }` for navigation only; the server never trusts it back |

No member-management, invitation or profile route accepts or returns the billing-manager permission.

## Reports

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| POST | `time-tracking/reports/run/` | Any member | Body: a report definition. Runs with the caller's entitlement. |
| GET, POST | `time-tracking/reports/saved/` | Any member (guests: list and open only) | List, save |
| GET | `time-tracking/reports/saved/<report_id>/` | Any member | Definition (project ids outside the caller's entitlement removed) |
| GET | `time-tracking/reports/saved/<report_id>/run/` | Any member | Result for the caller's entitlement; also the target of shared links |
| PATCH, DELETE | `time-tracking/reports/saved/<report_id>/` | Creator or workspace admin | FR-045 |

Result:

```json
{
  "computed_at": "2026-12-25T09:14:03Z",
  "scope": "projects",
  "columns": ["hours", "billable_hours", "approved_hours"],
  "rows": [ { "key": { "type": "project", "id": "uuid", "label": "Kestrel" }, "minutes": 5400, "billable_minutes": 4800, "approved_minutes": 3600 } ],
  "totals": { "minutes": 5400, "billable_minutes": 4800, "approved_minutes": 3600 }
}
```

For money viewers `columns` also lists `value`, `cost`, `margin`, and each row and the totals carry `"money": [ { "currency": "EUR", "value": "…", "cost": "…", "margin": "…", "unpriced_minutes": 0 } ]`. `profitability_by_project` answers `403 billing_permission_required` for others. `scope` is `all`, `projects` or `self`.

## Exports

All routes require billing manager or workspace admin at the time of the request (FR-047).

| Method | Path | Purpose |
|--------|------|---------|
| GET, POST | `time-tracking/exports/` | List; run. POST body `{ "kind": "billing" \| "payout", "period": "2026-12", "layout"?, "file_format"?, "scope": { "project_id" \| "client_name" \| "user_ids" } }` answers `202` with the export record |
| GET | `time-tracking/exports/<export_id>/` | Record with status, files (name, currency, row and unpriced counts), produced-at, sent-at |
| GET | `time-tracking/exports/<export_id>/files/<index>/download/` | Re-checks permission, then `302` to a URL valid for 60 seconds. `410` after the 7-day window. |
| POST | `time-tracking/exports/<export_id>/mark-sent/` | Records who and when; locks the covered weeks against reopening |

## Calendar

All routes act on the caller's own feed.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `time-tracking/calendar/feed/` | `{ "host", "last_synced_at", "last_status", "last_failure_category", "failure_excerpt", "is_paused" }` or `null`. Never the address. |
| PUT | `time-tracking/calendar/feed/` | Body `{ "address" }`. Validates, stores encrypted, queues a read, resumes a paused feed. |
| DELETE | `time-tracking/calendar/feed/` | Removes the address and unconverted suggestions |
| POST | `time-tracking/calendar/feed/sync/` | Sync now, once a minute |
| GET | `time-tracking/calendar/suggestions/?week=<week>` | Unconverted suggestions for that week; pre-filled work item only if the caller can open it now |
| POST | `time-tracking/calendar/suggestions/<suggestion_id>/convert/` | Body `{ "issue_id"?, "include_title"?: false }`. Creates an entry with origin `calendar` under the entry rules. |

When calendar suggestions are off for the workspace every calendar route answers `403 {"code": "calendar_suggestions_disabled"}` and no feed is read.

## Settings

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `time-tracking/settings/` | Any member | Rounding increment, calendar suggestions on or off. `default_approver` and `internal_calendar_servers` only for workspace admins. |
| PATCH | `time-tracking/settings/` | Workspace admin | `default_approver_id`, `rounding_increment`, `is_calendar_suggestions_enabled`, `internal_calendar_servers` (the last refused with `403` unless the instance capability is on) |
| PATCH | existing project update route | Project admin | `client_name`, `is_billable_by_default`, `is_time_tracking_enabled` |

## Instance (`/api/instances/…`, instance administrators)

- `GET /api/instances/` config gains `is_time_tracking_enabled` and `is_internal_calendar_servers_enabled`.
- The existing configuration endpoint accepts the keys `ENABLE_TIME_TRACKING`, `TIME_TRACKING_INTERNAL_CALENDAR_SERVERS` and `TIME_TRACKING_INTERNAL_CALENDAR_NETWORKS`. The last two have no effect, and report as off, when the build is not self-managed.

## Changed existing routes

- Deleting a work item or project (single and bulk, app and public API) answers `409 approved_time_exists` when approved time exists.
- Work-item activity lists gain entries with `field: "time_entry"`.
