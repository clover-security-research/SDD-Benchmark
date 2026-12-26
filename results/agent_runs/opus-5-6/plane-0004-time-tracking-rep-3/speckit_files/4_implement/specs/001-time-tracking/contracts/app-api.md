# Contract: App API

Session-authenticated, under `/api/`. `W` = `/api/workspaces/{slug}`. Views in `apps/api/plane/app/views/time_tracking/`, URLs in `app/urls/time_tracking.py`. Access, locking and redaction rules are in [access-and-locking.md](./access-and-locking.md) and are not repeated here.

## Conventions

- Minutes are integers. Dates are `YYYY-MM-DD`; weeks are named by their Monday. Amounts are strings, such as `"120.00"`, with a separate `currency`.
- `duration` in requests is text (`"1h 30m"`, `"1.5"`, `"90m"`).
- Errors: `{"error": "<text>", "code": "<code>", …}`. Clients use `code`.
- Lists use the existing cursor pagination.
- Responses are not cached and carry `Cache-Control: no-store`.
- Members of the workspace who lack the role for an action get `403 forbidden`. People outside the workspace get the same 403 as existing workspace routes.

| Code | HTTP | Meaning |
|---|---|---|
| `feature_disabled` | 404 | instance switch off |
| `work_item_not_found` | 404 | missing, elsewhere, or not accessible; always identical |
| `time_tracking_disabled` | 400 | project switch off |
| `invalid_duration`, `invalid_date`, `invalid_input` | 400 | with `field` |
| `forbidden` | 403 | role |
| `self_approval`, `not_approver` | 403 | |
| `week_locked` | 409 | week approved |
| `invalid_state` | 409 | with `status` |
| `content_changed` | 409 | with `content_version` and redacted `changes` |
| `below_other_entries` | 409 | cell value under the other entries; with `other_minutes` and `entry_ids` |
| `row_has_time`, `week_has_time`, `already_converted` | 409 | |
| `timer_changed`, `timer_needs_attention` | 409 | with `timer` |
| `approved_time_exists` | 409 | with `work_items` (identifiers), `hidden_count` |
| `in_sent_export` | 409 | with `export` name |
| `already_sent`, `week_changed`, `lines_already_sent` | 409 | |
| `missing_rates` | 409 | with `gaps`: person, kind, dates |
| `sync_too_soon` | 429 | with `retry_after` |

## Work-item time

| Method and path | Who | Notes |
|---|---|---|
| `GET W/work-items/{issue_id}/worklogs/` | can open item | `{total_minutes, estimate_minutes?, remaining_minutes?, can_log, results[]}` newest first |
| `POST W/work-items/{issue_id}/worklogs/` | can open item | `{spent_on, duration, description?, is_billable?, member_id?}`; source `manual` |
| `PATCH W/worklogs/{id}/` | owner or project admin | same fields plus `work_item` |
| `DELETE W/worklogs/{id}/` | owner or project admin | 204 |
| `GET W/work-items/{issue_id}/time-impact/` | can open item | `{entry_count, minutes, has_approved_time}` for delete dialogs |
| `GET W/projects/{project_id}/time-impact/` | people who may delete the project | same |

Worklog: `{id, work_item_id, member_id, spent_on, duration_minutes, description, is_billable, source, created_by_id, is_locked, can_edit}`. Finance viewers also get `value` and `currency`, or `value: null, value_missing: "no_rate"`. For others those keys do not exist.

Worklog URLs carry no project ID, so an answer cannot depend on whether a guessed project exists.

## Timer

| Method and path | Body | Result |
|---|---|---|
| `GET /api/users/me/timer/` | | `{timer: null \| Timer, server_time}` |
| `POST W/timer/` | `{work_item}` | 201 `{timer, saved_entry?}`; saves the earlier timer first, or `timer_needs_attention` |
| `POST /api/users/me/timer/{id}/stop/` | | freezes the time; repeating it is harmless |
| `POST /api/users/me/timer/{id}/save/` | `{duration?, spent_on?, description?, is_billable?, work_item?}` | 201 worklog, source `timer` |
| `DELETE /api/users/me/timer/{id}/` | | discard |

Timer: `{id, workspace_slug, work_item: {id, identifier, title} | null, started_at, stopped_at, elapsed_minutes, is_capped, blocked_reason}`. The work item is null when it can no longer be opened.

## Timesheet

| Method and path | Notes |
|---|---|
| `GET W/timesheets/me/?week=` | own week; default is the current one. Updates `last_opened_at` on the calendar feed |
| `PUT W/timesheets/me/cells/` | `{week, work_item_id, date, duration}`; an empty duration clears the timesheet entry |
| `POST W/timesheets/me/rows/` | `{week, reference}` link, identifier or UUID |
| `DELETE W/timesheets/me/rows/{row_id}/` | only without time |
| `GET W/timesheets/me/recent-work-items/?search=` | items of the last 30 days, still openable, at most 25 |
| `POST W/timesheets/me/import/` | multipart `file`, `week`, `confirm_existing?` → `{created}` or 400 `{rows: [{line, code, message}]}` |
| `POST W/timesheets/me/submit/` | `{week}` |

Week: `{id | null, week_start, status, content_version, goes_to: {basis, member_id | null}, total_minutes, billable_minutes, days: [{date, minutes, is_over_24h}], rows: [{row_id | null, work_item | restricted, cells: [{date, minutes, timesheet_minutes, other_minutes, entry_ids}]}], rejection_reason, approved_by, approved_at}`.

There is no route to read another person's timesheet other than approvals.

## Approvals

| Method and path | Who | Notes |
|---|---|---|
| `GET W/timesheets/approvals/` | any member | weeks waiting for the caller; all submitted weeks for admins, except their own is marked `can_approve: false`. `?status=approved` lists the weeks already approved instead: all for admins, otherwise those the caller approved |
| `GET W/timesheets/{id}/` | author, approver, workspace admin | redacted detail: entries by project, `content_version`, flags `edited_after_submission`, `entered_by_other`, `over_24h_days` |
| `POST W/timesheets/{id}/approve/` | approver, admin | `{content_version}` required |
| `POST W/timesheets/approve-selected/` | approver, admin | `{items: [{id, content_version}]}` ≤ 50 → 200 with a result per item |
| `POST W/timesheets/{id}/reject/` | approver, admin | `{reason}` |
| `POST W/timesheets/{id}/reopen/` | admin | |
| `GET W/timesheets/{id}/activity/` | author, approver, admin | redacted |
| `GET, POST W/timesheets/{id}/comments/` | author, approver, admin | `{body}` |

For anyone else, `{id}` gives 404, the same as for an unknown ID. After approval, the person who approved it keeps read access while they are an active member.

## Calendar

Only the caller's own; there is no parameter for another person.

| Method and path | Notes |
|---|---|
| `GET W/calendar-feed/` | `{is_connected, host, last_success_at, is_paused, failure: {code, http_status, extract} \| null}` |
| `PUT W/calendar-feed/` | `{url}`; starts a sync |
| `DELETE W/calendar-feed/` | |
| `POST W/calendar-feed/sync/` | 202, or `sync_too_soon` |
| `GET W/calendar-suggestions/?week=` | pending |
| `POST W/calendar-suggestions/{id}/convert/` | `{work_item, spent_on?, duration?, is_billable?, description?}` |

GET and DELETE keep working when suggestions are turned off for the workspace.

## Settings, members and rates

| Method and path | Who | Notes |
|---|---|---|
| `GET W/time-settings/` | workspace admin | |
| `PATCH W/time-settings/` | workspace admin | `{default_approver_id?, rounding_minutes?, is_calendar_enabled?}` |
| `GET W/time-config/` | any member | `{rounding_minutes, is_calendar_enabled, is_finance_viewer, can_approve}` for the UI |
| `PUT W/members/{pk}/billing-manager/` | workspace admin | `{is_billing_manager}` |
| `GET W/rates/` | finance viewer | per member: contractor mark, rates |
| `POST W/rates/`; `PATCH, DELETE W/rates/{id}/` | finance viewer | `{member_id, kind, project_id?, amount, currency, effective_from}` |
| `PUT W/rates/members/{member_id}/` | finance viewer | `{is_contractor}` |
| `GET W/rates/changes/` | finance viewer | history |

Client name, Billable by default and the tracking toggle use the existing project PATCH, which already requires a project admin.

## Reports

| Method and path | Who |
|---|---|
| `POST W/time-reports/run/` | any member; body is a definition; `profitability` needs a finance viewer |
| `GET, POST W/time-reports/` | any member |
| `GET W/time-reports/{id}/`, `GET …/{id}/run/` | any member |
| `PATCH, DELETE W/time-reports/{id}/` | creator or workspace admin |

```json
{
  "type": "utilization | hours_by_project | profitability | custom",
  "date_range": { "preset": "this_month" },
  "group_by": "project | person | client | week | label",
  "filters": {
    "project_ids": [], "clients": [], "member_ids": [],
    "is_billable": null, "status": ["approved"]
  },
  "columns": ["hours", "billable_hours", "approved_hours", "value", "cost", "margin"],
  "order_by": "hours"
}
```

- `date_range` takes a preset (`this_week`, `last_week`, `this_month`, `last_month`, `last_90_days`) or `from` and `to`, at most 366 days. Presets use the workspace's timezone, so that people comparing a report get the same dates.
- Unknown keys are refused. Money columns, and ordering by them, give `403 forbidden` for non-finance callers of `run/`. In a **saved** report they are left out instead, and ordering falls back to `hours`, so a shared link still opens.
- Utilization is billable minutes divided by all minutes.
- Result: `{as_of, is_limited, hidden_filter_count, columns, rows, totals: {minutes…, money: [{currency, value, cost, margin}]}, notes}`. Notes: `labels_overlap`, `missing_rates`, `mixed_currencies`.
- A saved definition is returned with filters the viewer has no access to removed and counted.

## Exports

Finance viewers only; others get 403 without knowing whether an ID exists.

| Method and path | Notes |
|---|---|
| `POST W/time-exports/preview/` | `{kind, month, client? \| project_ids?}` → matched projects, unapproved weeks, entries left out, missing rates, totals |
| `POST W/time-exports/` | `{kind, format, month, client?, project_ids, include_already_sent?, xero?}` → 202 or `missing_rates` |
| `GET W/time-exports/`, `GET …/{id}/` | |
| `GET W/time-exports/{id}/download/` | streams the file; checked on each request; `Content-Disposition: attachment`, `nosniff` |
| `POST W/time-exports/{id}/mark-sent/` | cannot be undone |

For a client export, `project_ids` must be the projects confirmed in the preview. If the match has changed since, the request is refused with the new list, because a project admin can edit a client name at any time.

## Instance admin

Existing `PATCH /api/instances/configurations/` with keys `IS_TIME_TRACKING_ENABLED` and `TIME_TRACKING_CALENDAR_ALLOWLIST` (comma-separated hosts, IPs or CIDR ranges). `GET /api/instances/` adds `is_time_tracking_enabled` only; the allow list is returned only by the admin configuration endpoint.

## Changed existing endpoints

| Endpoint | Change |
|---|---|
| Work-item, intake and project deletion (app and public) | may answer `409 approved_time_exists` |
| Project list and detail (app and public) | `client_name` only for active project members and finance viewers |
| Member list | `is_billing_manager` for workspace admins only |
| Notifications list | includes time notifications in the "all" tab |
