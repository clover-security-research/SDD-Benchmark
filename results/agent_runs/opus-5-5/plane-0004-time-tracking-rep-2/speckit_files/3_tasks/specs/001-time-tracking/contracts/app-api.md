# Contract: Web App API (`/api/...`, session auth)

**Feature**: `001-time-tracking` | Served by `plane.app` views in `apps/api/plane/app/views/time_tracking/`, routed in `apps/api/plane/app/urls/time_tracking.py`.

## Conventions

- **Feature flag**: Every endpoint first runs the `TimeTrackingFeatureEnabled` check. When the instance flag `IS_TIME_TRACKING_ENABLED` is off, the response is `404 {"error": "time_tracking_unavailable"}` (FR-066).
- **Membership**: The caller must be an active workspace member, otherwise `403`.
- **Durations**: Always given as integer `duration_minutes`.
- **Dates**: `YYYY-MM-DD`.
- **Weeks**: Identified by `week_start` (a Monday).
- **Money fields**: These are present **only** when `can_view_money` is true (workspace admin or `is_billing_manager`). For everyone else the keys are **absent**, not `null` (FR-052). They are marked 💰 below.

### Common errors

| HTTP | `error` | When |
|---|---|---|
| 400 | `time_tracking_disabled` | The work item's project has time tracking off (FR-003) |
| 400 | `validation_error` | `{"fields": {"<field>": ["message"]}}` (US1-8) |
| 403 | `forbidden` | Role or ownership check failed |
| 404 | `work_item_not_found` | Any resolution or access failure, with message "Work item not found or not accessible" (FR-013). The body is identical for every cause. |
| 409 | `timesheet_locked` | The target or source week is approved (FR-029) |
| 409 | `timesheet_changed` | Approve version mismatch. The body includes `"timesheet": <latest card>` (FR-036) |
| 409 | `work_item_has_approved_time` | Work-item delete guard (FR-031). Includes `approved_minutes`. |
| 409 | `reopen_blocked_by_sent_export` | FR-030 |
| 429 | `sync_rate_limited` | Includes `next_allowed_at` (FR-054) |

Base path: `/api/workspaces/{slug}/time-tracking/`, abbreviated **`TT`** below.

---

## 1. Settings

| Method & path | Who | Body / Response |
|---|---|---|
| `GET TT/settings/` | Any member | `{rounding_increment, calendar_suggestions_enabled, default_approver_id, can_view_money, is_workspace_admin}` |
| `PATCH TT/settings/` | Workspace admin | Any of `{rounding_increment ∈ {1,5,6,15}, calendar_suggestions_enabled, default_approver_id \| null}`. The default approver must be an active member. |
| `PATCH /api/workspaces/{slug}/members/{member_id}/billing-manager/` | Workspace admin | `{is_billing_manager: bool}` → `200` member row. Applies from the member's next request (FR-040). |
| `PATCH /api/workspaces/{slug}/projects/{project_id}/` | Project admin | **Existing** endpoint. Now also accepts `client_name` (≤ 255 characters) and `is_billable_by_default` (FR-065). |

## 2. Time entries (work item Time tab), FR-001–FR-009

| Method & path | Who | Notes |
|---|---|---|
| `GET /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/` | Anyone who can open the work item | Returns `{entries: TimeEntry[] (newest first), totals: {logged_minutes, estimate_minutes \| null, remaining_minutes \| null, 💰value_by_currency?}}` |
| `POST …/time-entries/` | Member or guest for themselves; project admin for any project member | Body: `{date, duration_minutes, description?, is_billable?, owner_id?, source?: "manual"}`. `owner_id` defaults to the caller, and a non-admin passing another id gets `403`. The server rounds the duration. Returns `201 TimeEntry`. |
| `PATCH …/time-entries/{entry_id}/` | Entry owner or project admin | Any of `{date, duration_minutes, description, is_billable, issue_id}`. Moving to another work item uses `issue_id` and repeats the create checks on the target, failing with `404 work_item_not_found`. |
| `DELETE …/time-entries/{entry_id}/` | Entry owner or project admin | Returns `204`. `409 timesheet_locked` if the week is approved. |
| `GET TT/rounding-preview/?minutes=7` | Any member | `{rounded_minutes: 15}`. The client can also compute this locally with `@plane/utils` (FR-008). |

`TimeEntry` (hours view):

```json
{
  "id": "uuid",
  "issue_id": "uuid",
  "project_id": "uuid",
  "owner": {"id": "uuid", "display_name": "…", "avatar_url": "…"},
  "date": "2027-01-04",
  "duration_minutes": 90,
  "description": "…",
  "is_billable": true,
  "source": "timer|manual|timesheet|calendar|api",
  "approval_status": "open|approved",
  "timesheet_status": "draft|submitted|approved",
  "created_by_id": "uuid",
  "updated_by_id": "uuid|null",
  "created_at": "…",
  "updated_at": "…"
}
```

💰 `TimeEntryMoney` adds `{"bill_rate": "120.00", "currency": "EUR", "value": "180.00"}`. `bill_rate` and `value` are `null` when there is no rate.

## 3. Timer, FR-002

| Method & path | Who | Notes |
|---|---|---|
| `GET TT/timer/` | Self | `{timer: {issue: {id, project_id, identifier: "KF-142", name}, started_at} \| null, server_now}` |
| `POST TT/timer/start/` | Self | Body: `{issue_id}`. Runs the create-entry access checks (time tracking on, can open). Stops any running timer and saves it as a `timer` entry dated on its start day in the user's timezone (duration = elapsed, capped at 1440, rounded). Returns `{timer, stopped_timer_result: null \| {status: "saved", entry} \| {status: "discarded", reason: "timesheet_locked" \| "work_item_not_accessible" \| "time_tracking_disabled", elapsed_minutes}}` |
| `POST TT/timer/stop/` | Self | Body: `{duration_minutes, description?, is_billable?}` saves the entry. Body `{discard: true}` deletes the timer without an entry. If saving fails with `timesheet_locked`, the response is `409` and the timer is **kept**, so the user can log the time elsewhere and then discard. Access lost or the project turned off: `409 {"error":"timer_discarded", reason}` and the timer is deleted (edge cases). |

## 4. Timesheet, FR-010–FR-019, FR-022

| Method & path | Who | Notes |
|---|---|---|
| `GET TT/timesheets/me/?week_start=YYYY-MM-DD` | Self | Without a parameter, returns the current week in the user's timezone. Creates a `draft` timesheet if there is none (FR-010) and stamps `CalendarFeed.last_timesheet_opened_at`. Returns a `TimesheetGrid` (below). |
| `POST TT/timesheets/me/rows/` | Self | Body: `{week_start, reference}`, where `reference` is a URL, `IDENT-123` or UUID. Returns `201 TimesheetRow`, or `404 work_item_not_found` (FR-012, FR-013). `409 timesheet_locked` if the week is approved. |
| `DELETE TT/timesheets/me/rows/{row_id}/?delete_entries=true` | Self | `409 {"error":"row_has_entries"}` unless `delete_entries=true`. `409 timesheet_locked` if the week is approved (FR-015). |
| `PUT TT/timesheets/me/cells/` | Self | Body: `{issue_id, date, duration_minutes}`. `0` or `null` deletes the `timesheet`-source entry. Returns `{cell_total_minutes, entry: TimeEntry \| null, timesheet_version}` (FR-016). |
| `GET TT/work-items/recent/?q=` | Self | Up to 20 items: `[{id, identifier, name, state, priority, project}]`, accessible items only, last 30 days (FR-014). |
| `GET TT/timesheets/me/approver-preview/?week_start=` | Self | `{routed_to: "user" \| "admins", approver: {id, display_name} \| null}` (FR-022). |
| `POST TT/timesheets/me/submit/` | Self | Body: `{week_start}`. Returns `200 TimesheetGrid`. Allowed from `draft` only, including zero hours (FR-018). |
| `POST TT/timesheets/me/import/` | Self | `multipart/form-data` with `file` (CSV, see [export-formats.md §4](./export-formats.md)). Returns `{created: n, rejected: [{line, reason}]}`. Each line is all-or-nothing (FR-019). |
| `GET TT/timesheets/{timesheet_id}/activity/` | Owner, routed approver, workspace admin | `TimesheetActivity[]` |

`TimesheetGrid`:

```json
{
  "id": "uuid",
  "week_start": "2027-01-04",
  "status": "draft|submitted|approved",
  "version": 7,
  "submitted_at": null,
  "routed_to": null,
  "approver": null,
  "reject_reason": "",
  "rounding_increment": 15,
  "rows": [
    {
      "id": "uuid",
      "sort_order": 65535,
      "issue": {"id": "uuid", "identifier": "KF-142", "name": "…", "state": {"id": "…", "name": "…", "group": "…", "color": "…"}, "priority": "high", "project": {"id": "…", "name": "…", "identifier": "KF", "is_time_tracking_enabled": true}},
      "cells": {"2027-01-04": {"total_minutes": 90, "timesheet_entry_id": "uuid|null", "timesheet_minutes": 60}}
    }
  ],
  "day_totals": {"2027-01-04": 90},
  "total_minutes": 90,
  "billable_minutes": 60,
  "suggestions": []
}
```

`suggestions` is filled when a calendar feed is connected (§8). Rows for work items the caller can no longer open keep `identifier` and the totals but have `name = null` and `"accessible": false` (edge case "person removed").

## 5. Approvals, FR-020–FR-036

| Method & path | Who | Notes |
|---|---|---|
| `GET TT/approvals/?status=submitted` | Any member | Returns only weeks where `approver = me`, plus, for workspace admins, every submitted week (FR-025). Each item is an `ApprovalCard`. |
| `GET TT/approvals/{timesheet_id}/` | Stored approver or workspace admin | `ApprovalCard`. Everyone else gets `403` (FR-024). |
| `POST TT/approvals/{timesheet_id}/approve/` | Stored approver or workspace admin; not the owner unless `allow_self_approval` | Body: `{version}`. Returns `200 ApprovalCard`, or `409 timesheet_changed` with the latest card (FR-036). |
| `POST TT/approvals/{timesheet_id}/reject/` | Same | Body: `{reason}`. A non-empty reason is required (FR-026). |
| `POST TT/approvals/{timesheet_id}/comment/` | Same, plus the owner | Body: `{comment}`. Stored as `TimesheetActivity(commented)`. |
| `POST TT/approvals/bulk-approve/` | Same | Body: `{items: [{timesheet_id, version}]}` → `{results: [{timesheet_id, status: "approved" \| "changed" \| "forbidden" \| "invalid_state", timesheet?}]}`. Each item uses its own transaction (FR-028). |
| `POST TT/approvals/{timesheet_id}/reopen/` | Workspace admin | Returns `200`, or `409 reopen_blocked_by_sent_export` (FR-030). |

`ApprovalCard`:

```json
{
  "timesheet_id": "uuid",
  "version": 7,
  "status": "submitted",
  "owner": {"id": "…", "display_name": "…", "avatar_url": "…"},
  "week_start": "2027-01-04",
  "submitted_at": "…",
  "routed_to": "user|admins",
  "approver": {"id": "…", "display_name": "…"},
  "is_self_approval_allowed": false,
  "total_minutes": 2400,
  "billable_minutes": 1800,
  "projects": [
    {
      "project": {"id": "…", "name": "Kestrel Web"},
      "total_minutes": 1200,
      "billable_minutes": 900,
      "details_visible": true,
      "entries": [{"id": "…", "date": "…", "duration_minutes": 60, "is_billable": true, "description": "…", "issue": {"id": "…", "identifier": "KF-142", "name": "…"}}]
    },
    {
      "project": {"id": "…", "name": "Internal"},
      "total_minutes": 1200,
      "billable_minutes": 900,
      "details_visible": false,
      "entries": null
    }
  ],
  "activity": []
}
```

`details_visible = false` whenever the viewer is not an active project member of that project, or is a restricted guest there (FR-034). The card has no money fields for anyone, so the approval UI shows hours only.

## 6. Rate card, FR-037–FR-040 (billing managers and workspace admins only; everyone else gets `403`)

| Method & path | Notes |
|---|---|
| `GET TT/rates/?member_id=` | `[{id, member_id, project_id \| null, effective_from, bill_rate, cost_rate \| null, currency}]` |
| `POST TT/rates/` | Create a default or override rate. Override rows refuse `cost_rate`. |
| `PATCH TT/rates/{rate_id}/` | Edit. Re-resolves the member's entries in the same transaction. |
| `DELETE TT/rates/{rate_id}/` | Delete. Same re-resolution. |
| `GET TT/rates/audit/?member_id=` | `RateAuditLog[]` (FR-039) |

## 7. Reports, FR-041–FR-047

| Method & path | Who | Notes |
|---|---|---|
| `POST TT/reports/run/` | Any member | Body: `{definition}` (schema in [data-model.md §2.9](../data-model.md)) or `{builtin: "utilization" \| "hours_by_project" \| "profitability", date_range}`. Returns a `ReportResult`. |
| `GET TT/reports/saved/` | Any member | `[{id, name, definition, created_by, created_at, can_edit}]` |
| `POST TT/reports/saved/` | Any member | `{name, definition}` |
| `PATCH/DELETE TT/reports/saved/{id}/` | Creator or workspace admin, otherwise `403` (FR-047) | |
| `GET TT/reports/saved/{id}/result/` | Any workspace member (the share link target, FR-044) | Returns a `ReportResult` computed with **the viewer's** scope. Non-members get `404`. |

`ReportResult`:

```json
{
  "definition": {},
  "computed_at": "2027-01-11T08:59:12Z",
  "scope": {"all_projects": false, "money": false},
  "group_by": "project",
  "label_totals_may_exceed_total": false,
  "rows": [{"key": "uuid|string", "label": "Kestrel Web", "hours": "40.00", "billable_hours": "30.00", "approved_hours": "24.00", "utilization": "0.75"}],
  "totals": {"hours": "…", "billable_hours": "…", "approved_hours": "…"}
}
```

💰 When `scope.money` is true, each row and the totals also carry `"money": [{"currency": "EUR", "value": "…", "cost": "…", "margin": "…", "missing_rate_minutes": 30}]`.

- Rows are limited to projects where the viewer is an active member, unless the viewer is an admin or billing manager. `filters.project_ids` is **intersected** with that scope, so a filter can never add projects (FR-042).
- Results are cached for 600 s per `(workspace, definition hash, scope hash)` (FR-045, research §R9).

## 8. Calendar feed, FR-053–FR-063 (owner only)

| Method & path | Notes |
|---|---|
| `GET TT/calendar-feed/` | `{connected: bool, host, last_synced_at, last_attempt_at, last_status, last_http_status, last_response_excerpt, consecutive_failures, is_paused, next_manual_sync_at, workspace_enabled}`. The URL is **never** returned. |
| `PUT TT/calendar-feed/` | `{url}` must be http(s). Stores it encrypted, sets `host`, resets the failures and the pause, and queues a sync. `403 {"error":"calendar_suggestions_disabled"}` when the workspace toggle is off (FR-063). |
| `DELETE TT/calendar-feed/` | Hard-deletes the feed and its unconverted suggestions (FR-061). |
| `POST TT/calendar-feed/sync/` | Returns `202`, or `429 sync_rate_limited {next_allowed_at}`. Also clears the pause. |
| `GET TT/calendar-suggestions/?week_start=` | `[{id, date, starts_at, ends_at, duration_minutes, title, suggested_issue: {id, identifier, name} \| null}]`. `suggested_issue` is re-checked with `can_open_issue` on every read. |
| `POST TT/calendar-suggestions/{id}/convert/` | Body: `{issue_id, duration_minutes?, description?, is_billable?}`. Creates an entry with `source="calendar"` under all entry rules. Returns `201 TimeEntry`. A suggestion that was already converted returns `409`. |

`last_response_excerpt` is plain text, at most 2,048 characters, and is empty when `last_status == "address_not_allowed"` (FR-060).

## 9. Exports, FR-048–FR-051 (billing managers and workspace admins only; everyone else gets `403`)

| Method & path | Notes |
|---|---|
| `GET TT/exports/` | `[{id, kind, format, period_start, period_end, scope, status, currencies, row_count, missing_rate_count, requested_by, created_at, completed_at, sent_at, sent_by}]` |
| `POST TT/exports/` | `{kind: "billing" \| "payout", format: "csv" \| "xero_csv", month: "YYYY-MM", scope?: {project_id} \| {client_name}, options?: {invoice_number, due_date, account_code, tax_type}}` → `202 {id, status: "queued"}` |
| `GET TT/exports/{id}/download/` | Re-checks permission, then returns `{url, expires_in: 600}`, a presigned URL generated per request. `410` once expired. |
| `POST TT/exports/{id}/mark-sent/` | Sets `sent_at` and `sent_by`. Allowed only once. |

## 10. Instance (God mode), FR-062, FR-066

The existing `GET/PATCH /api/instances/configurations/` (instance admin) handles the keys `IS_TIME_TRACKING_ENABLED`, `TIME_TRACKING_CALENDAR_ALLOWED_HOSTS` and `TIME_TRACKING_CALENDAR_ALLOWED_IPS`. When `IS_SELF_MANAGED` is false, a PATCH of the two allowlist keys returns `400`.

The existing public `GET /api/instances/` adds `config.is_time_tracking_enabled: bool`.

## 11. Changed existing endpoints

- Work-item delete, single (`IssueViewSet.destroy`), bulk (`BulkDeleteIssuesEndpoint`) and archived: before deleting, these return `409 work_item_has_approved_time` (FR-031).
- Workspace members list: each member row adds `is_billing_manager`.
- Project detail and list: add `client_name` and `is_billable_by_default`.
