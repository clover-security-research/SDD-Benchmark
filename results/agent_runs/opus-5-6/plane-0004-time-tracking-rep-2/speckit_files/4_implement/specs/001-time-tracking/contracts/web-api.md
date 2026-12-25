# Contract: Web app API

Session-authenticated, in `plane.app`. `W` = `/api/workspaces/{slug}`. JSON; dates `YYYY-MM-DD`; durations as `duration_minutes` in responses. Entities are defined in [data-model.md](../data-model.md).

## Conventions

- Errors: `{"error": "<text>", "code": "<code>", …}`.
- Inputs accept `duration` as text (`1h 30m`, `1.5`, `90m`) or `duration_minutes`.
- Every endpoint first checks that the feature is available and the caller is an active workspace member. All reads use the primary database.
- **Money keys are absent** for callers who are not rate viewers.
- Lists are cursor-paginated like existing endpoints.

| Code | HTTP | Meaning |
|---|---|---|
| `time_tracking_unavailable` | 404 | Off for the instance or plan |
| `time_tracking_disabled` | 400 | Off for the project |
| `work_item_not_found` | 404 | Missing, elsewhere, or not openable; always identical |
| `not_found` | 404 | Any other record the caller may not access |
| `invalid_duration`, `daily_limit_exceeded` | 400 | |
| `cell_below_other_entries` | 400 | Includes the IDs of the entries to edit |
| `week_locked` | 409 | Week is approved |
| `week_changed` | 409 | Includes `current_version` and `changes[]` |
| `invalid_transition` | 409 | Includes the current status |
| `approver_changed` | 409 | Caller is no longer eligible; week was re-routed |
| `self_approval_not_allowed` | 403 | |
| `timer_state_changed` | 409 | Includes the current timer state |
| `approved_time_exists` | 409 | Item or project holds approved time; `approved_minutes` only if the caller may see it |
| `week_in_sent_export` | 409 | Includes `export_id` and name (caller is a workspace admin) |
| `export_outdated`, `already_sent`, `unresolved_rates` | 409 | Export cannot be marked as sent |
| `rate_limited` | 429 | Sync now within a minute |

## Capabilities

`GET W/time/me/` → `{is_rate_viewer, is_workspace_admin, pending_approvals, rounding_increment, is_calendar_enabled, are_private_calendars_available}`

## Worklogs

`I` = `W/projects/{project_id}/issues/{issue_id}`. If the caller cannot open the item, these answer exactly as `GET I/` does.

| Method and path | Purpose |
|---|---|
| `GET I/worklogs/` | Entries, newest first. Rate viewers also get `value: {amount, currency}` or `{amount: null, reason: "no_rate"}` on billable entries |
| `GET I/worklogs/summary/` | `{total_minutes, estimate_minutes, remaining_minutes, has_approved_time}`; estimate fields null without time estimates |
| `POST I/worklogs/` | `{duration, date, description?, is_billable?, user_id?}` → 201. `user_id` needs project admin rights |
| `PATCH W/worklogs/{id}/` | Any of `duration, date, description, is_billable, issue_id`. `user` and `source` are refused |
| `DELETE W/worklogs/{id}/` | 204 |

`source` is set by the server. A `PATCH` that moves an entry checks both items, both projects and both weeks.

## Timer

| Method and path | Purpose |
|---|---|
| `GET W/time/timer/` | `{running, held[], running_elsewhere}` |
| `POST W/time/timer/` | `{issue_id}` → `{running, saved_worklog?, held?}` for the timer it replaced |
| `POST W/time/timer/{id}/stop/` | Timer moves to `held` |
| `POST W/time/timer/{id}/log/` | `{duration, description?, is_billable?, issue_id?, date?}` → 201 entry; timer removed |
| `DELETE W/time/timer/{id}/` | Discard |

`running_elsewhere` is `null` or `{started_at}`; nothing about the item, project or workspace.

## Timesheets

| Method and path | Purpose |
|---|---|
| `GET W/time/timesheets/current/?date=` | Own week containing `date` (default: today in the caller's timezone); creates it |
| `GET W/time/timesheets/{id}/` | Owner, current approver, workspace admin |
| `GET W/time/work-items/search/?q=` | Own recent, openable items (30 days) for Add row |
| `POST W/time/timesheets/{id}/rows/` | `{reference}`: link, identifier or ID → row |
| `DELETE W/time/timesheets/{id}/rows/{row_id}/` | Refused while it holds hours |
| `PUT W/time/timesheets/{id}/cells/` | `{issue_id, date, duration}`; empty or 0 removes the timesheet entry |
| `POST W/time/timesheets/{id}/import/` | Multipart CSV → `{created, errors: [{line, code}]}` |

The week contains `status`, `version`, `entries[]`, `rows[]`, `expected_approver {kind, user?, reason}` (draft) or `approver` (later). When the reader is the owner and cannot open an item, its row is `{issue_id, is_accessible: false}` with no other details. Approvers and admins see everything.

Import columns: `date, work_item, duration, description, billable`; the last two are optional.

Links are parsed locally. Accepted: this instance's origin, this workspace's slug, and the `/browse/{ID}`, `/projects/{uuid}/issues/{uuid}` and `/projects/{uuid}/archives/issues/{uuid}` paths.

## Approval

| Method and path | Body and result |
|---|---|
| `POST …/{id}/submit/` | → week |
| `POST …/{id}/approve/` | `{version}` (required) → week, `week_changed` or `approver_changed` |
| `POST …/{id}/reject/` | `{reason}` (required) |
| `POST …/{id}/reopen/` | Workspace admin |
| `GET …/{id}/changes/?since_version=` | Changes above that version; default: since submission |
| `GET …/{id}/activity/`, `GET`/`POST …/{id}/comments/` | |
| `GET W/time/approvals/?status=` | Weeks routed to the caller, or all for workspace admins: person, minutes, billable minutes, version, change count |
| `POST W/time/approvals/bulk-approve/` | `{items: [{id, version}]}`, max 100 → `{results: [{id, status, code?}]}`; HTTP 200, each independent |

`…` = `W/time/timesheets`.

## Rates and billing profiles

Rate viewers only (404 for others). Granting billing manager: workspace admins only.

| Method and path | Purpose |
|---|---|
| `GET W/time/rates/` | People with current and dated rates, overrides, contractor marker |
| `POST W/time/rates/`, `PATCH`/`DELETE W/time/rates/{id}/` | 403 `own_rate` for a billing manager's own rate |
| `GET W/time/rates/history/` | Old value, new value, author, time |
| `PATCH W/time/billing-profiles/{user_id}/` | `{is_hourly_contractor}` or, for admins, `{is_billing_manager}` |

## Reports

| Method and path | Purpose |
|---|---|
| `GET W/time/reports/` | Built-in reports the caller may use, and saved reports |
| `POST W/time/reports/`; `PATCH`/`DELETE W/time/reports/{id}/` | Change: creator or workspace admin |
| `GET W/time/reports/{id_or_key}/results/` | Run a saved or built-in report |
| `POST W/time/reports/preview/` | Run an unsaved definition |

Result:

```json
{
  "calculated_at": "2026-12-25T10:00:00Z",
  "is_limited": true,
  "hidden_filter_count": 0,
  "columns": ["minutes", "billable_minutes", "approved_minutes"],
  "groups": [{"key": "…", "label": "…", "minutes": 90, "billable_minutes": 90, "approved_minutes": 0}],
  "totals": {"minutes": 90, "billable_minutes": 90, "approved_minutes": 0}
}
```

For rate viewers each group and the totals also have `money: [{currency, value, cost, margin, margin_unavailable_reason?}]` and `entries_without_rate`. A filter on something the viewer cannot see still applies; only its name is hidden, and it counts in `hidden_filter_count`.

## Exports

Rate viewers only (404 for others).

| Method and path | Purpose |
|---|---|
| `GET W/time/exports/`, `GET W/time/exports/{id}/` | Status, summary, files (ID, name, currency, total) |
| `POST W/time/exports/` | `{kind, month, client_name? or project_id?, format?}` → 202 |
| `GET W/time/exports/{id}/lines/?status=no_rate` | |
| `POST W/time/exports/{id}/lines/exclude/` | `{line_ids}`; only `no_rate` lines |
| `POST W/time/exports/{id}/files/{file_id}/download/` | `{url}` valid for 60 s |
| `POST W/time/exports/{id}/mark-sent/` | Irreversible |

## Calendar

Always the caller's own feed; there is no way to name another person's.

| Method and path | Purpose |
|---|---|
| `GET W/time/calendar/` | `{host, status, last_success_at, last_http_status, error_code, response_kind, response_excerpt}` or 404 |
| `PUT W/time/calendar/` | `{url}`; the address is never returned |
| `DELETE W/time/calendar/` | Deletes address, responses and unconverted suggestions |
| `POST W/time/calendar/sync/` | 202, or 429 |
| `GET W/time/calendar/suggestions/?week_start=` | |
| `POST W/time/calendar/suggestions/{id}/convert/` | `{issue_id?, include_title?: false}` → 201; repeated calls return 409 `already_converted` |

## Settings

| Method and path | Who |
|---|---|
| `GET`/`PATCH W/time/settings/` | Workspace admins |
| `GET W/time/lead-confirmations/` | Workspace admins; unconfirmed leads of projects with time tracking |
| `POST W/time/lead-confirmations/` | `{items: [{project_id, lead_id}]}`; refused per item if the lead has changed |
| `DELETE W/time/lead-confirmations/{project_id}/` | Workspace admins |
| `GET W/time/audit-log/` | Workspace admins |
| `PATCH W/projects/{id}/` (existing) | Adds `client_name`, `is_time_billable_by_default`, `is_time_tracking_enabled` |

## Changes to existing endpoints

- Work item, bulk, intake and project deletion can return 409 `approved_time_exists`.
- `GET /api/instances/` adds `config.is_time_tracking_enabled`.
- Notification list, unread count and mark-all-read include the new entity names.
