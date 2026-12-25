# Contract: Application API (session-authenticated)

Base path: `/api/workspaces/{slug}/` — served by `plane/app/urls/time_tracking.py`, session authentication (`BaseSessionAuthentication`), JSON.

Who may call each endpoint is in [access-matrix.md](./access-matrix.md). Entities are in [../data-model.md](../data-model.md).

## Rules that hold for every endpoint

1. **Instance switch**: when `ENABLE_TIME_TRACKING` is off, every endpoint here answers `403 {"code": "time_tracking_unavailable"}`.
2. **Workspace isolation**: every id in a path or body is looked up inside `{slug}`'s workspace. An id from another workspace is `404`, the same as an id that does not exist (FR-061).
3. **Membership**: the caller must be an active member of the workspace; otherwise `403`.
4. **System-set fields** (`source`, `logged_by`, `timesheet`, `workspace`, `project`, approval fields, `revision`, audit fields) are ignored if sent; they are never writable (FR-002).
5. **Money**: the fields `bill_rate`, `cost_rate`, `value`, `cost`, `margin`, `amount` and `currency` appear only in responses documented as "money viewers only", and only when the caller is currently a billing manager or workspace admin. For everyone else the keys are absent, not null (FR-035).
6. **Errors** have the shape `{"error": "<human text>", "code": "<machine code>", ...details}`.

### Error codes

| HTTP | `code` | When |
|---|---|---|
| 403 | `time_tracking_unavailable` | instance switch off |
| 403 | `time_tracking_disabled` | the work item's project has time tracking off (create, move, timer start, row add, convert) — FR-004 |
| 404 | `work_item_not_found` | a work-item reference that does not resolve **or** that the caller may not open; body is identical in both cases and contains no work-item or project data — FR-015 |
| 403 | `not_allowed` | caller lacks the role or relationship required |
| 409 | `week_approved` | the write would create, change, move or delete an entry or row in an approved week — FR-025 |
| 409 | `timesheet_changed` | approval `revision` does not match; body includes the current approval card — FR-024 |
| 409 | `invalid_state` | transition not valid from the current status |
| 403 | `self_approval` | caller is the week's author — FR-021 |
| 400 | `reason_required` | reject without a reason — FR-026 |
| 400 | `daily_limit_exceeded` | person's total for the day would exceed 24 h — FR-008 |
| 400 | `cell_below_logged` | grid total lower than timer/manual entries; body lists `entry_ids` |
| 400 | `invalid_duration` | unparseable or out of 1–1,440 minutes |
| 400 | `validation_error` | any other field validation; `errors` holds per-field messages |
| 409 | `has_approved_time` | deleting a work item or project that holds approved time (returned by the existing delete endpoints) — FR-031 |
| 409 | `export_sent` | reopening a week contained in a sent export — FR-028 |
| 429 | `sync_rate_limited` | "Sync now" more than once a minute — FR-050 |
| 400 | `address_not_allowed` | calendar address refused; no further detail — FR-053 |

## Capabilities

`GET time/me/` → what the caller may do right now.

```json
{
  "is_enabled": true,
  "can_see_money": false,
  "can_view_reports": true,
  "can_approve": true,
  "can_manage_settings": false,
  "is_calendar_available": true,
  "rounding_minutes": 15,
  "timezone": "Europe/Oslo"
}
```

## Time entries

`TimeEntry` object (all viewers):

```json
{
  "id": "uuid", "issue_id": "uuid", "project_id": "uuid",
  "user_id": "uuid", "logged_by_id": "uuid",
  "date": "2026-12-21", "minutes": 90, "description": "…",
  "is_billable": true, "source": "manual",
  "timesheet_id": "uuid", "is_approved": false,
  "created_at": "…", "updated_at": "…"
}
```

Money viewers only: each entry additionally has `"value": {"amount": "187.50", "currency": "EUR"}` or `"value": null` with `"no_rate": true`.

| Method & path | Purpose | Notes |
|---|---|---|
| `GET projects/{project_id}/issues/{issue_id}/time-entries/` | Time tab | Returns `{"totals": {"logged_minutes", "estimate_minutes"?, "remaining_minutes"?}, "results": [TimeEntry…]}`, newest first, cursor-paginated. Caller must be able to open the work item (FR-010). |
| `POST projects/{project_id}/issues/{issue_id}/time-entries/` | Log time (source `manual`) | Body: `{"duration": "1h 30m", "date": "2026-12-21", "description"?, "is_billable"?, "user_id"?}`. `user_id` other than the caller requires FR-006. `201` → TimeEntry. |
| `PATCH time/entries/{entry_id}/` | Edit / move | Body: any of `duration`, `date`, `description`, `is_billable`, `issue` (a work-item reference). Changing `date` or `issue` is a move: both weeks must be unapproved and the target must pass the create rules. |
| `DELETE time/entries/{entry_id}/` | Delete | `204`. |

## Timer

| Method & path | Purpose | Notes |
|---|---|---|
| `GET time/timer/` | Current timer | `{"timer": null}` or `{"timer": {"issue_id", "identifier", "name", "project_id", "started_at", "stopped_at", "measured_minutes"?}}`. Work-item fields are present only while the caller can still open it. |
| `POST time/timer/start/` | Start | Body: `{"issue_id": "uuid"}`. If a timer is running it is saved first. `201` → `{"timer": …, "previous": {"saved_entry_id": "uuid"} \| {"discarded": true, "elapsed_minutes": 47, "code": "week_approved"} \| null}`. |
| `POST time/timer/stop/` | Stop; open the form | `200` → `{"timer": {…, "stopped_at", "measured_minutes": 45, "date": "2026-12-21", "is_billable_default": true}}`. If the time can no longer be logged: `200` → `{"discarded": true, "elapsed_minutes": 45, "code": "time_tracking_disabled"}`. |
| `POST time/timer/save/` | Save the stopped timer | Body: `{"duration"?, "description"?, "is_billable"?}`; duration may not exceed the measured cap. `201` → TimeEntry with `source: "timer"`. |
| `DELETE time/timer/` | Discard | `204`. |

## Timesheets

| Method & path | Purpose | Notes |
|---|---|---|
| `GET time/timesheets/{week}/` | My week | `{week}` is an ISO date; it is normalised to its Monday. Creates the timesheet if missing (FR-012). Always the caller's own (FR-018). |
| `POST time/timesheets/{week}/rows/` | Add row | Body: `{"reference": "<link \| KF-142 \| uuid>"}`. Errors: `work_item_not_found`, `time_tracking_disabled`, `week_approved`. |
| `DELETE time/timesheets/{week}/rows/{row_id}/` | Remove an empty row | |
| `PUT time/timesheets/{week}/cells/` | Set a cell total | Body: `{"issue_id", "date", "duration"}`; empty `duration` clears the grid entry. Returns the updated row. |
| `GET time/timesheets/work-item-search/?q=` | Add-row search | Only work items the caller was assigned, created, commented on or logged time on in the last 30 days, can open now, in projects with tracking on. Max 20. |
| `POST time/timesheets/{week}/import/` | Import a week | `multipart/form-data`, one CSV ≤ 1 MB, ≤ 500 rows, columns `work_item,date,duration,description,billable`. `200` → `{"saved": 12, "failed": [{"row": 4, "code": "work_item_not_found"}, …]}`. Each row goes through the same resolver and cell rule as the grid (FR-017). |
| `GET time/timesheets/{week}/approver-preview/` | "Goes to: …" | `{"approver": {"id", "display_name"} \| null, "routed_to_admins": bool, "has_eligible_approver": bool}` |
| `POST time/timesheets/{week}/submit/` | Submit | Allowed with zero hours (FR-019). |
| `GET time/timesheets/{week}/activity/` | Week activity and comments | Author view. |
| `POST time/timesheets/{week}/comments/` | Comment on own week | |

`Timesheet` response:

```json
{
  "id": "uuid", "week_start": "2026-12-21", "status": "draft", "revision": 7,
  "approver": {"id": "uuid", "display_name": "…"}, "routed_to_admins": false,
  "rejection_reason": "",
  "rows": [
    {
      "row_id": "uuid|null",
      "issue": {"id": "uuid", "identifier": "KF-142", "name": "…", "state_id": "uuid",
                "priority": "high", "project_id": "uuid", "can_log": true},
      "cells": {"2026-12-21": {"minutes": 120, "grid_minutes": 30}, "…": {}}
    },
    {
      "row_id": null,
      "issue": {"identifier": "KF-90", "can_log": false},
      "cells": {"2026-12-22": {"minutes": 60, "grid_minutes": 60}}
    }
  ],
  "totals": {"minutes": 180, "billable_minutes": 120}
}
```

The second row shows a work item the caller can no longer open: identifier and own hours only (US2 scenario 8, FR-016).

## Approvals

| Method & path | Purpose | Notes |
|---|---|---|
| `GET time/approvals/?status=submitted` | Queue | Weeks where the caller is the stored approver, plus all submitted weeks for workspace admins. Never includes the caller's own week as approvable. |
| `GET time/approvals/{timesheet_id}/` | Approval card | See below. |
| `POST time/approvals/{timesheet_id}/approve/` | Approve | Body: `{"revision": 7}` (required). |
| `POST time/approvals/{timesheet_id}/reject/` | Reject | Body: `{"reason": "…"}` (required, non-blank). |
| `POST time/approvals/bulk-approve/` | Approve selected | Body: `{"items": [{"timesheet_id", "revision"}, …]}` (≤ 50). `200` → `{"results": [{"timesheet_id", "ok": true} \| {"timesheet_id", "ok": false, "code": "timesheet_changed"}]}`. Each item is its own transaction (FR-027). |
| `POST time/approvals/{timesheet_id}/reopen/` | Reopen | Workspace admins only. |
| `GET/POST time/approvals/{timesheet_id}/comments/` | Comments | |
| `GET time/approvals/{timesheet_id}/activity/` | Activity | |

Approval card:

```json
{
  "id": "uuid", "user": {"id", "display_name", "avatar_url"},
  "week_start": "2026-12-21", "status": "submitted", "revision": 7,
  "total_minutes": 2280, "billable_minutes": 1800,
  "projects": [
    {"project_id": "uuid", "minutes": 1500,
     "entries": [{"id", "issue_id", "identifier", "name", "date", "minutes", "description", "is_billable", "source", "logged_by_id"}]}
  ],
  "other_projects_minutes": 780,
  "can_approve": true
}
```

`projects` lists only projects the caller can open; everything else is the single `other_projects_minutes` number (FR-029). No money fields for any role.

## Rate card (money viewers only)

| Method & path | Purpose |
|---|---|
| `GET time/rates/?user_id=&project_id=` | List rates |
| `POST time/rates/` | Body: `{"user_id", "project_id"?, "bill_rate", "cost_rate"?, "currency", "effective_from"}` |
| `PATCH time/rates/{rate_id}/`, `DELETE time/rates/{rate_id}/` | Change / remove |
| `GET time/rates/history/` | Rate-card change log (who, when, what) |

## Billing managers

| Method & path | Purpose | Notes |
|---|---|---|
| `GET time/billing-managers/` | List designations | Workspace admins and billing managers. |
| `PUT time/billing-managers/{user_id}/` | Grant | Workspace admins only; `user_id` must be an active member of this workspace. |
| `DELETE time/billing-managers/{user_id}/` | Revoke | Workspace admins only. |

There is no other route that changes the designation (FR-036).

## Reports

| Method & path | Purpose | Notes |
|---|---|---|
| `POST time/reports/run/` | Run a built-in or ad-hoc report | Body: `{"kind", "date_from", "date_to", "group_by", "filters": {…}}` |
| `GET time/reports/saved/` | List saved reports | Non-guest members and billing managers. |
| `POST time/reports/saved/` | Save | |
| `GET time/reports/saved/{report_id}/` | Definition, rendered for the caller | Filter ids outside the caller's access are returned as `"hidden_filters": <count>` (FR-042). |
| `GET time/reports/saved/{report_id}/run/` | Run a saved report | |
| `PATCH/DELETE time/reports/saved/{report_id}/` | Change / delete | Creator or workspace admin (FR-041). |
| `GET time/reports/filter-options/` | Projects, people, labels, clients the caller may filter by | Only within the caller's access. |

Run response:

```json
{
  "as_of": "2026-12-25T10:20:00Z",
  "limited": true,
  "group_by": "project",
  "rows": [{"key": "uuid", "label": "Kestrel Field", "minutes": 5400, "billable_minutes": 4200, "approved_minutes": 3600}],
  "totals": {"minutes": 5400, "billable_minutes": 4200, "approved_minutes": 3600}
}
```

Money viewers only: each row and `totals` additionally carry `"money": [{"currency": "EUR", "value": "…", "cost": "…", "margin": "…"}]` (one element per currency, nothing converted) and `"no_rate_minutes"`. `kind: "profitability_by_project"` answers `403 not_allowed` to everyone else (FR-039).

Scope is recomputed from the caller's current access on every call; results are shared only between callers with the same access (research E2).

## Exports (money viewers only — every endpoint, including download)

| Method & path | Purpose | Notes |
|---|---|---|
| `POST time/exports/preview/` | Counts and warnings before generating | Body as for create. → `{"entries": 412, "weeks": 37, "warnings": [{"entry_id", "user_id", "date", "code": "no_rate"}]}` |
| `POST time/exports/` | Generate | Body: `{"kind": "billing", "format": "standard"\|"xero", "month": "2026-11", "project_id" \| "client_name"}` or `{"kind": "payout", "month": "2026-11", "user_ids"?}`. `202` → export with `status: "queued"`. |
| `GET time/exports/` | List | Includes `is_stale`, `sent_at`, `created_by`, `files: [{"index", "filename", "currency", "row_count"}]`. Never a URL or storage key. |
| `GET time/exports/{export_id}/files/{index}/` | Download | Entitlement is checked on this request; the body is streamed by the API with `Content-Disposition: attachment`, `Cache-Control: no-store`. There is no shareable link (FR-044). |
| `POST time/exports/{export_id}/mark-sent/` | Mark as sent | Permanent (FR-048). |

File columns — billing standard: `date, person, work_item, title, description, hours, bill_rate, currency, amount`. Billing Xero: `ContactName, InvoiceNumber, InvoiceDate, DueDate, Description, Quantity, UnitAmount, AccountCode, TaxType, Currency`. Payout (one file per currency): `person, email, approved_hours, cost_rate, currency, amount`. All user-entered text is written so spreadsheets treat it as text (FR-047).

## Calendar

All endpoints act on the caller's own feed only.

| Method & path | Purpose | Notes |
|---|---|---|
| `GET time/calendar/feed/` | Panel state | `{"feed": null}` or see below. |
| `PUT time/calendar/feed/` | Connect or replace | Body: `{"url": "https://…"}`. The address is never returned. Triggers a sync. Syntax and scheme are checked here; the destination is checked when it is fetched. |
| `DELETE time/calendar/feed/` | Disconnect | Deletes the address and unconverted suggestions (FR-057). |
| `POST time/calendar/feed/sync/` | Sync now | At most once per 60 s. Resumes a paused feed. |
| `GET time/calendar/suggestions/?week=` | Suggestions for the current or previous week | Unconverted only. |
| `POST time/calendar/suggestions/{id}/convert/` | Turn into an entry | Body: `{"issue_id"?, "duration"?, "description"?, "is_billable"?}`. Same rules as a manual entry; source `calendar`. |
| `DELETE time/calendar/suggestions/{id}/` | Dismiss | |

Feed panel:

```json
{
  "feed": {
    "host": "calendar.example.com",
    "last_synced_at": "2026-12-25T10:15:00Z",
    "status": "http_error",
    "http_status": 404,
    "excerpt": "<!DOCTYPE html><title>Not found</title>…",
    "is_paused": false,
    "can_sync_at": "2026-12-25T10:16:00Z"
  }
}
```

`excerpt` is a plain string of at most 2,048 bytes, already redacted; clients must render it as text. For `status: "address_not_allowed"`, `http_status` and `excerpt` are absent (FR-053).

Suggestion: `{"id", "starts_at", "ends_at", "minutes", "title", "is_private", "issue": {"id", "identifier", "name", "project_id"} | null}` — `issue` only if the caller can open it now and its project has tracking on (FR-055).

## Settings

| Method & path | Purpose | Notes |
|---|---|---|
| `GET time/settings/` | Workspace time settings | Members read `rounding_minutes` and `is_calendar_enabled`; admins read everything. |
| `PATCH time/settings/` | Update | Workspace admins. Fields: `default_approver_id`, `rounding_minutes` (1, 5, 6, 15), `is_calendar_enabled`, `calendar_own_network_hosts`. The last is rejected with `not_allowed` unless the instance permits own-network servers. |
| `GET projects/{project_id}/time-settings/` | Project time settings | `{"is_time_tracking_enabled", "client_name", "is_billable_by_default"}`; `client_name` only for project admins and money viewers. |
| `PATCH projects/{project_id}/time-settings/` | Update | Project admins. |

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| Work-item delete (single and bulk), intake delete, project delete | `409 has_approved_time` when approved time exists; unapproved time is deleted with the item (FR-031). |
| `GET /api/instances/` | adds `is_time_tracking_enabled` and `is_calendar_own_network_allowed` to the config block. |
| Instance configuration (`/api/instances/configurations/`, instance admins) | accepts `ENABLE_TIME_TRACKING`, `CALENDAR_OWN_NETWORK_ENABLED`, `CALENDAR_OWN_NETWORK_CIDRS`; ranges are validated on save (research C2). |
| Notifications list | includes `entity_name` `timesheet` and `calendar_feed`. |
| Workspace member removal / leave | also removes the member's billing-manager designation and re-routes weeks waiting on them. |
| Public site (`/api/public/…`) | **no change**: no time data is added to any published response (FR-010). |
