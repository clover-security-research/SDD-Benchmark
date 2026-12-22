# Contract: Internal App API (session-authenticated)

**Feature**: `001-time-tracking` | Base: `/api/workspaces/<str:slug>/` (registered in `apps/api/plane/app/urls/time_tracking.py`,
included from `plane/app/urls/__init__.py`). Authentication uses the existing session auth for the web app (`plane/app/views/base.py::BaseAPIView`).

Conventions
- Every endpoint first checks the instance flag (R-17). When it is off → `404 {"error_code": "feature_disabled"}`.
- Caller must be an **active** workspace member (FR-055); otherwise `403`.
- Durations in responses are integer `duration_minutes`. Inputs accept `duration_minutes` (int) **or** `duration` (string, FR-007).
- Money fields (marked 💰) are **present only** when `can_view_money` (workspace admin or billing manager). Otherwise the key is absent (FR-009).
- Errors use `{"error": "<human message>", "error_code": "<code>", ...}`. Codes are listed in [errors-and-permissions.md](./errors-and-permissions.md).
- Dates are `YYYY-MM-DD`. Week ids are the Monday date.

---

## 1. Time entries (Time tab) — US1

| Method & path | Who | Notes |
|---|---|---|
| `GET projects/<uuid:project_id>/issues/<uuid:issue_id>/time-entries/` | anyone who can open the issue | newest first; `{"totals": {...}, "results": [TimeEntry]}` |
| `POST projects/<project_id>/issues/<issue_id>/time-entries/` | self; project admin for project members | body `TimeEntryCreate`; source forced to `manual` |
| `PATCH time-entries/<uuid:entry_id>/` | owner; project admin (same project) | `duration`, `date`, `description`, `is_billable` |
| `DELETE time-entries/<uuid:entry_id>/` | owner; project admin (same project) | 204 |

`TimeEntryCreate`
```json
{ "duration": "1h 30m", "date": "2027-03-01", "description": "", "is_billable": true, "person_id": "<uuid, optional, project admin only>" }
```

`TimeEntry` (response)
```json
{
  "id": "uuid", "issue_id": "uuid", "project_id": "uuid", "person_id": "uuid", "created_by_id": "uuid",
  "date": "2027-03-01", "duration_minutes": 90, "description": "", "is_billable": true,
  "source": "manual", "approval_status": "draft", "timesheet_id": "uuid", "created_at": "…", "updated_at": "…",
  "value": {"amount": "180.00", "currency": "EUR", "bill_rate": "120.00"}   // 💰 or null-amount + "no_rate": true
}
```

`totals`: `{"logged_minutes": 540, "estimate_minutes": 600 | absent, "remaining_minutes": 60 | absent, "value": {...} 💰}`.
Estimate and remaining are present only when the project's active estimate is of type `time` (`packages/constants/src/estimates.ts` `TIME`).

Not-accessible issue, including a restricted guest on someone else's item → `404 work_item_not_found` (US1 scenario 9).

## 2. Timer — US1

| Method & path | Notes |
|---|---|
| `GET time/timer/` | `{"timer": null}` or `{"timer": {"issue": IssueHeader, "started_at": "…", "server_now": "…"}}` |
| `POST time/timer/start/` | body `{"issue_id"}`. Stops and saves any running timer (returns it as `saved_entry`) and starts the new one. `201` |
| `POST time/timer/stop/` | body `{"duration"?, "date"?, "description"?, "is_billable"?, "discard"?: bool}`. Creates a `timer` entry and deletes the timer atomically. No timer → `200 {"stopped": false}` (idempotent). Issue no longer accessible or tracking off → timer discarded, `409 timer_discarded` with `reason`. Week approved → `409 timesheet_locked` (timer kept so the user can pick another date) |

`IssueHeader` = `{id, project_id, project_identifier, sequence_id, name, state: {id,name,group,color}, priority}`. This is the peek-overview header data (FR-012).

## 3. Timesheet — US2, US3

| Method & path | Notes |
|---|---|
| `GET time/timesheets/me/?week=YYYY-MM-DD` | Gets or creates the caller's week (defaults to the current week in the user's timezone). Updates `owner_last_opened_at`. Returns `Timesheet` |
| `POST time/timesheets/<uuid:id>/rows/` | body `{"reference": "<url|PROJ-123|uuid>"}` → `201 Row` (or `200` existing row). Errors: `404 work_item_not_found` (identical body), `409 time_tracking_disabled` |
| `DELETE time/timesheets/<id>/rows/<uuid:row_id>/` | Only when the row has no entries |
| `PUT time/timesheets/<id>/cells/` | body `{"issue_id", "date", "duration": "1.5" | ""}` → upsert/delete the caller's `timesheet`-source entry (FR-014). Returns `{cell_total_minutes, entry: TimeEntry|null, day_total_minutes, day_over_24h: bool}` |
| `GET time/timesheets/<id>/cells/<uuid:issue_id>/<date>/` | Entries of that cell, for detail edit |
| `POST time/timesheets/<id>/import/` | multipart CSV (`date, work item, hours, notes`) → `{"created": n, "rejected": [{"line": 3, "error_code": "work_item_not_found"}]}` (FR-017) |
| `GET time/timesheets/<id>/route-preview/` | `{"kind": "project_lead"|"default_approver"|"workspace_admins", "approver": {id, display_name}|null}` (FR-029) |
| `POST time/timesheets/<id>/submit/` | Allowed with zero hours. `draft → submitted` |
| `GET time/timesheets/<id>/activity/` | `TimesheetActivity[]` |
| `GET/POST time/timesheets/<id>/comments/` | author, effective approvers, workspace admins |

The `<id>` in all write paths must belong to the caller (FR-015). Otherwise `404 timesheet_not_found`. Project-admin edits of other people's
entries go through §1, not through the grid.

`Timesheet`
```json
{
  "id": "uuid", "week_start": "2027-03-01", "status": "draft", "version": 7,
  "submitted_version": null, "changed_since_submission": false,
  "approver": {"kind": "project_lead", "user": {"id": "…", "display_name": "Ana Ruiz"}} ,
  "reject_reason": null,
  "rows": [{"id": "uuid", "issue": IssueHeader, "sort_order": 65535,
            "cells": {"2027-03-02": {"total_minutes": 120, "timesheet_entry_id": "uuid|null", "entry_count": 2}}}],
  "day_totals": {"2027-03-02": 480},
  "total_minutes": 2400, "billable_minutes": 1800,
  "calendar_suggestions": [Suggestion]            // only if calendar suggestions are on and a feed is connected
}
```

## 4. Approvals — US3

| Method & path | Notes |
|---|---|
| `GET time/approvals/?status=submitted` | Cards routed to the caller (all submitted except own for workspace admins). Guests who lead projects see only theirs (FR-038/039) |
| `GET time/approvals/<uuid:timesheet_id>/` | One `ApprovalCard` |
| `POST time/approvals/<id>/approve/` | body `{"version": 7}` → `200 ApprovalCard`; `409 timesheet_changed` (with fresh `card`); `409 timesheet_not_pending`; `403 self_approval_forbidden`; `403 not_approver` |
| `POST time/approvals/bulk-approve/` | body `{"items": [{"timesheet_id", "version"}]}` → `{"results": [{"timesheet_id", "outcome": "approved"|"changed_since_opened"|"no_longer_pending"|"forbidden"}]}` |
| `POST time/approvals/<id>/reject/` | body `{"reason": "non-empty"}`. Empty → `400 reason_required` |
| `POST time/timesheets/<id>/reopen/` | workspace admin only. Week in a sent export → `409 export_sent` |

`ApprovalCard` = `{timesheet: Timesheet-summary, person, total_minutes, billable_minutes, changed_since_submission, version,
projects: [{project, minutes, billable_minutes, entries: [TimeEntry]}]}`. There is **no** money even for billing managers, because approval is about hours. This keeps one shape.

## 5. Rate card & billing managers — US4 (admin or billing manager only; others `403`)

| Method & path | Notes |
|---|---|
| `GET time/rates/?person_id=` | `MemberRate[]` grouped by person |
| `POST time/rates/` | `{person_id, project_id?, bill_rate, cost_rate?, currency, effective_from}` |
| `PATCH/DELETE time/rates/<uuid:id>/` | |
| `GET time/rates/audit-log/` | `RateCardAuditLog[]` |
| `PATCH members/<uuid:member_id>/billing-manager/` | **workspace admin only**: `{"is_billing_manager": true}` |

## 6. Reports — US5

| Method & path | Notes |
|---|---|
| `GET time/reports/builtin/<str:key>/?from=&to=` | `key ∈ utilization_by_person, hours_by_project, profitability_by_project`. Profitability without money permission → columns limited to hours (rows still shown) |
| `POST time/reports/run/` | body `ReportDefinition` → `ReportResult` |
| `GET/POST time/reports/saved/` | list / create `SavedTimeReport` |
| `GET/PATCH/DELETE time/reports/saved/<uuid:id>/` | edit and delete: creator, billing manager or admin |
| `GET time/reports/saved/<id>/result/` | computed **for the caller's scope** (FR-045) |

`ReportDefinition` = `{"from": "2027-03-01", "to": "2027-03-31", "group_by": ["project", "person"], "filters": {"project_ids": [], "person_ids": [], "billable": true|false|null, "approval_status": "approved"|"unapproved"|null}}`.

`ReportResult` = `{"columns": ["hours", "billable_hours", "approved_hours", "value"💰, "cost"💰, "margin"💰], "rows": [{"group": {...}, "hours": 12.5, ...}], "totals": {...}, "computed_at": "…", "currency_breakdown"💰: {...}}`.
The `columns` list itself also omits money columns for non-money viewers.

## 7. Exports — US6 (admin or billing manager only; others `403`)

| Method & path | Notes |
|---|---|
| `GET time/exports/` | list with `requested_by`, `kind`, `period_month`, `scope`, `status`, `sent_at` |
| `POST time/exports/` | `{"kind": "billing", "format": "csv"|"xero_csv", "period_month": "2027-03-01", "scope": {"client_name": "Kestrel Client X"} | {"project_ids": [...]}}` or `{"kind": "payout", "period_month", "scope": {"person_ids"?: []}}` → `202` |
| `GET time/exports/<uuid:id>/download/` | Re-checks the role and `expires_at`, then `302` to a 60 s presigned URL. Expired → `410 export_expired` |
| `POST time/exports/<id>/mark-sent/` | sets `sent_at`, `sent_by` |

## 8. Calendar — US7 (self only)

| Method & path | Notes |
|---|---|
| `GET time/calendar-feed/` | `{"feed": null}` or `{"host", "last_synced_at", "last_attempt_at", "last_status", "last_http_status", "last_error_name", "last_response_excerpt", "is_paused", "next_sync_allowed_at"}`. **Never** the URL |
| `PUT time/calendar-feed/` | `{"url": "webcal://…|https://…"}` → stores encrypted, queues the first read, `200 feed` |
| `DELETE time/calendar-feed/` | removes the feed and unconverted suggestions |
| `POST time/calendar-feed/sync/` | `202` or `429 sync_rate_limited` with `retry_after_seconds` |
| `GET time/calendar-suggestions/?week=` | `Suggestion[]` (`{id, date, starts_at, ends_at, title, duration_minutes, prefill_issue: IssueHeader|null, converted_entry_id}`) |
| `POST time/calendar-suggestions/<uuid:id>/convert/` | `{"issue_id", "duration"?}` → `201 TimeEntry` with source `calendar`. Already converted → `200` with the existing entry, no new entry |

When calendar suggestions are off for the workspace, these endpoints return `404 feature_disabled`.

## 9. Settings — US8

| Method & path | Who |
|---|---|
| `GET time/settings/` | any member (non-admins get `rounding_minutes`, `is_calendar_suggestions_enabled` only) |
| `PATCH time/settings/` | workspace admin: `{default_approver_id, rounding_minutes, is_calendar_suggestions_enabled, allowed_calendar_hosts, allowed_calendar_networks}` |
| `GET projects/<project_id>/time-settings/` | project members |
| `PATCH projects/<project_id>/time-settings/` | project admin: `{client_name, is_billable_by_default}`. `is_time_tracking_enabled` stays on the existing project PATCH |

## 10. Search for rows — US2

`GET time/work-item-search/?q=` → up to 20 `IssueHeader`s from items the caller was assigned to, created, commented on or logged time on in
the last 30 days, intersected with `accessible_issue_queryset` (FR-013, US2 scenario 2).
