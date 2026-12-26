# Contract: Web-app API (session-authenticated)

**Feature**: `001-time-tracking` | Consumed by `apps/web` and `apps/admin` | Implemented in `apps/api/plane/app/views/time_tracking/`, routes in `apps/api/plane/app/urls/time_tracking.py`

Base path: `/api/workspaces/{slug}/`. Entities are described in [../data-model.md](../data-model.md); decisions referenced as R-nn are in [../research.md](../research.md).

## Rules that apply to every route

1. **Feature switch**: instance switch off → `404` for every route here.
2. **Workspace**: the caller must be an active member of `{slug}`. Every id in a path or body (timesheet, row, entry, timer, feed, suggestion, report, export, person, project, work item) is looked up inside that workspace and inside the caller's entitlement; anything else is `404` with the generic body. A `workspace` or `workspace_id` value in a body or query string is ignored.
3. **Not found is uniform**: `404 {"error": "Not found", "code": "NOT_FOUND"}` is used for: does not exist, other workspace, other person's, work item the caller cannot open. These cases are not distinguishable by status, body or timing-relevant extra queries (the resolver runs the same queries on each path).
4. **System-set fields** (`source`, `approval_state`, `timesheet`, `workspace`, `project`, `logged_by`, `revision`, approver fields) are rejected with `400` if present in a body.
5. **Money**: fields `bill_rate`, `cost_rate`, `value`, `cost`, `margin`, `amount`, `currency` appear only in responses marked **[money]**, which exist only for callers for whom `can_view_money` is true at the time of the request. For other callers the keys are absent (not `null`).
6. **Text** (descriptions, comments, reject reasons, client names, calendar titles, response excerpts) is plain text in and out.

Error codes (added to `apps/api/plane/utils/error_codes.py`):

| Code | Status | Meaning |
|---|---|---|
| `NOT_FOUND` | 404 | See rule 3 |
| `TIME_TRACKING_DISABLED` | 403 | Project switch is off for a work item the caller can open (FR-003) |
| `WEEK_LOCKED` | 409 | The week is approved (FR-026) |
| `DAY_LIMIT_EXCEEDED` | 400 | More than 24 h for that person and date (FR-009) |
| `INVALID_DURATION` | 400 | Not parseable or outside 1–1,440 minutes |
| `NOT_AWAITING_APPROVAL` | 409 | The week is not in `submitted` |
| `STALE_REVISION` | 409 | Content changed since it was shown; body contains the current content |
| `SELF_APPROVAL` | 403 | The caller is the author of the week |
| `EXPORT_SENT` | 409 | Reopen refused: an entry is in an export marked as sent |
| `EXPORT_STALE` | 409 | Mark as sent refused: entries changed since the file was produced |
| `HAS_APPROVED_TIME` | 409 | Work item / project deletion refused (FR-031) |
| `RATE_LIMITED` | 429 | Sync now / feed change more than once a minute |
| `FEED_ADDRESS_NOT_ALLOWED` | 400 | Feed address or a redirect target is not permitted (FR-047) |
| `RANGE_TOO_LARGE` | 400 | Report must be narrowed |

## Work item: Time tab and entries

| Method & path | Who | Behaviour |
|---|---|---|
| `GET projects/{project_id}/issues/{issue_id}/time-entries/` | Anyone who can open the work item | Totals (`logged_minutes`, `estimate_minutes` when the project uses time estimates, `remaining_minutes`) and entries newest first: `id, user, logged_by, date, minutes, description, is_billable, source, approval_state`. **[money]** adds `value` per entry |
| `POST projects/{project_id}/issues/{issue_id}/time-entries/` | Same; body `duration` or `minutes`, `date`, `description?`, `is_billable?`, `user?` | Creates a `manual` entry. `user` other than the caller is accepted only from an admin of this project for an active member of this project; otherwise `404`/`403` as rule 3 dictates for the work item and `403` for the role |
| `PATCH time-entries/{entry_id}/` | Owner of the entry; or project admin under FR-005 | Changes `minutes`/`duration`, `date`, `description`, `is_billable`, `issue` (reference; move). Both weeks and the destination work item are checked (edge case "entry moved") |
| `DELETE time-entries/{entry_id}/` | As PATCH | |

Existing routes that change behaviour: deleting a work item (single, bulk, intake) and deleting a project answer `409 HAS_APPROVED_TIME` when approved time exists.

## Timer

| Method & path | Behaviour |
|---|---|
| `GET time/timer/` | The caller's running timer in this workspace or `null`: `issue` summary, `started_at`, `server_now` |
| `POST time/timer/start/` body `issue` (reference) | Stops and saves any running timer, then starts. Response: new timer plus `stopped`: the saved entry, or `{saved: false, reason, elapsed_minutes}` when it could not be saved |
| `POST time/timer/stop/` body `minutes?`/`duration?`, `description?`, `is_billable?` | Creates a `timer` entry dated on the timer's start date; default minutes = elapsed, capped at 1,440 (`capped: true` in the response). When saving is impossible: `{saved: false, reason, elapsed_minutes}` and the timer is gone |
| `DELETE time/timer/` | Discards the timer |

## Timesheet

| Method & path | Behaviour |
|---|---|
| `GET time/timesheets/{week_start}/` | The caller's week (created as draft if missing; `week_start` must be a Monday): `status`, `revision`, `expected_approver` (person or `workspace_admins` or `none_available`), rows, cells (per work item and day: total minutes and minutes by source), entries, calendar suggestions when enabled. Rows for work items the caller can no longer open carry `details_available: false` and no work-item fields |
| `GET time/timesheets/work-item-search/?q=` | Recent work items of the caller (assigned, created, commented, logged; 30 days) that pass the resolver. Fields: `id, identifier, name, state, priority, project` |
| `POST time/timesheets/{week_start}/rows/` body `reference` | Link, identifier or id. Success: row with `identifier, name, state, priority, project`. Any failure: rule 3 |
| `DELETE time/timesheets/{week_start}/rows/{row_id}/` | Removes a row that has no hours |
| `PUT time/timesheets/{week_start}/cells/` body `issue`, `date`, `duration` | Sets the day total for the cell (R-06). `0` clears the grid entry |
| `POST time/timesheets/{week_start}/import/` CSV body, ≤ 256 KB, ≤ 500 lines | Per-line result: `line`, `status` (`created`, `not_found`, `invalid`, `locked`, `day_limit`). No work-item detail for failed lines |
| `POST time/timesheets/{week_start}/submit/` | `draft` → `submitted` |
| `GET time/timesheets/{timesheet_id}/activity/` | Author, effective approver, workspace admins |
| `GET/POST time/timesheets/{timesheet_id}/comments/` | Author, effective approver, workspace admins |

## Approvals

| Method & path | Who | Behaviour |
|---|---|---|
| `GET time/approvals/` | Any member | Submitted weeks whose effective approver is the caller; for workspace admins all submitted weeks; never the caller's own. Card: `timesheet_id, revision, person, total_minutes, billable_minutes, projects[]` with entries for projects the caller is a member of, plus `other_projects_minutes` (one number, no names). On-behalf entries have `logged_by`. **[money]** adds value per card |
| `POST time/approvals/approve/` body `items: [{timesheet_id, revision}]` | Effective approver or workspace admin | Each item processed separately; response `results: [{timesheet_id, status: approved | error, code?, current?}]` |
| `POST time/approvals/{timesheet_id}/reject/` body `reason` (required) | Same | `submitted` → `draft` |
| `POST time/approvals/{timesheet_id}/reopen/` | Workspace admin | `approved` → `submitted`, or `409 EXPORT_SENT` |

## Rates and billing managers  **[money]**

| Method & path | Who | Behaviour |
|---|---|---|
| `GET/POST time/rates/`, `PATCH/DELETE time/rates/{rate_id}/` | `can_view_money` | Rate card |
| `GET time/rates/activity/` | `can_view_money` | Who changed what and when, including flag changes |
| `GET time/billing-managers/` | Workspace admin | List |
| `PUT/DELETE time/billing-managers/{user_id}/` | Workspace admin | Grant / revoke. A billing manager who is not a workspace admin gets `403`, including for themselves |

## Reports

Guests without the billing-manager flag: `403` on every route in this section.

| Method & path | Behaviour |
|---|---|
| `POST time/reports/run/` body = report definition | Runs for the caller's access (R-09). Response: `columns`, `rows`, `calculated_at`, `scope: "all" | "member_projects"`. Columns for everyone: `hours, billable_hours, approved_hours`. **[money]** adds `value, cost, margin` per currency. `kind: profitability` → `403` without money access |
| `GET/POST time/reports/saved/` | List / create saved reports |
| `GET time/reports/saved/{report_id}/` | Definition, with filter ids the caller cannot see withheld (`hidden_filters: n`) |
| `POST time/reports/saved/{report_id}/run/` | Same as `run/` using the stored definition and the caller's access |
| `PATCH/DELETE time/reports/saved/{report_id}/` | Creator or workspace admin |

## Exports  **[money]**

Every route: `can_view_money` at the time of the request, else `403`.

| Method & path | Behaviour |
|---|---|
| `POST time/exports/` body `kind`, `format?`, `month`, `scope` | Queues the export; `202` with the record |
| `GET time/exports/` | Past exports: kind, period, scope, status, warnings, requested by, sent by/at. No URLs |
| `GET time/exports/{export_id}/download/` | `302` to a storage URL valid 5 minutes; `410` after the file expired |
| `POST time/exports/{export_id}/mark-sent/` | Records who/when, or `409 EXPORT_STALE` |

## Calendar

All routes act on the caller's own feed; there is no feed id in any path.

| Method & path | Behaviour |
|---|---|
| `GET time/calendar/` | `connected`, `host`, `last_synced_at`, `last_status`, `last_http_status`, `last_content_type`, `excerpt` (public feeds only), `is_paused`, `can_sync_at`. Never the address |
| `PUT time/calendar/` body `url` | Validates scheme, stores encrypted, queues a read. Shares the one-per-minute limit with sync |
| `POST time/calendar/sync/` | Queues a read; `429 RATE_LIMITED` within a minute |
| `DELETE time/calendar/` | Removes the address and unconverted suggestions |
| `POST time/calendar/suggestions/{suggestion_id}/convert/` body `issue?`, `duration?`, `description?`, `is_billable?` | Creates a `calendar` entry through the entry service; the suggestion is not offered again |
| `DELETE time/calendar/suggestions/{suggestion_id}/` | Dismisses a suggestion |

When calendar suggestions are off for the workspace: `GET` reports `enabled: false`, the other routes answer `403`.

## Settings

| Method & path | Who | Behaviour |
|---|---|---|
| `GET time/settings/` | Any member | `rounding_minutes`, `is_calendar_suggestions_enabled`, `default_approver`, `can_view_money`, `can_use_reports`, `is_workspace_admin` (for navigation only; the server re-checks everything) |
| `PATCH time/settings/` | Workspace admin | `default_approver` (active member of this workspace), `rounding_minutes` (1, 5, 6, 15), `is_calendar_suggestions_enabled` |
| `GET time/settings/calendar-servers/` | Workspace admin | Read-only copy of the instance list |
| `PATCH projects/{project_id}/` (existing) | Project admin | `is_time_tracking_enabled`, `client_name`, `is_billable_by_default` |

## Instance (`apps/admin`, base `/api/instances/`)

| Method & path | Who | Behaviour |
|---|---|---|
| `GET/PATCH configurations/` (existing) | Instance admin | Keys `IS_TIME_TRACKING_ENABLED`, `CALENDAR_INTERNAL_SERVERS`; the list is validated on save (see data-model.md) |
| `GET /api/instances/` (existing) | Anyone | Adds `is_time_tracking_enabled` to the config payload; the calendar-server list is not included |
