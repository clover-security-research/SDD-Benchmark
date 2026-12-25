# Contract: Web App API

Session-authenticated JSON under `/api/`. `W` = `/api/workspaces/{slug}`. Access rules: [access-matrix.md](./access-matrix.md). IDs are UUIDs, durations are integer minutes in responses, dates are `YYYY-MM-DD`. Lists use the existing cursor pagination.

## Errors

```json
{"error": "Time tracking is disabled for this project.", "code": "time_tracking_disabled"}
```

| Status | Codes |
|---|---|
| 400 | `invalid_duration`, `invalid_reference`, `foreign_link`, `below_other_entries`, `reason_required`, `invalid_definition`, `invalid_calendar_address`, `invalid_file`, `invalid_input` (any other malformed value) |
| 403 | `not_allowed`, `cannot_change_own_rate`, `own_timesheet` |
| 404 | `not_found` |
| 409 | `time_tracking_disabled`, `timesheet_approved`, `timesheet_changed`, `invalid_status`, `approver_required`, `timer_blocked`, `in_sent_export`, `approved_time_exists`, `export_outdated`, `already_sent` |
| 429 | `sync_too_soon` |
| 503 | `encryption_unavailable` |

Money and existence are never revealed in `error`.

## Entries

| Method and path | Purpose |
|---|---|
| GET `W/projects/{project_id}/issues/{issue_id}/time-entries/` | Time tab: `summary` and paginated `results` |
| POST same | Create |
| PATCH, DELETE `W/time-entries/{id}/` | Edit, move, delete |

Create body: `{"date", "duration", "description"?, "is_billable"?, "member_id"?}`. `duration` is `"1h 30m"`, `"1.5"` (hours), `"90m"`. PATCH may also carry `issue_id`. `source` in a request is ignored.

```json
{
  "summary": {"logged_minutes": 210, "estimate_minutes": null, "remaining_minutes": null},
  "results": [{
    "id": "…", "issue_id": "…", "project_id": "…", "member_id": "…",
    "date": "2026-12-21", "minutes": 90, "description": "…", "is_billable": true,
    "source": "manual", "timesheet_status": "draft", "can_edit": true
  }]
}
```

Finance viewers additionally get `value`, `currency` and `has_missing_rate` per entry.

**Duration grammar**: `Nh`, `Nm`, `Nh Nm` (space optional) or a decimal number with `.` meaning hours. Case-insensitive, surrounding spaces ignored. A bare number is always hours (`90` = 90 h, refused). Commas, signs, `1:30`, and results that are not 1–1,440 minutes are refused. Decimal hours round half-up to a minute.

## Timer

| Method and path | Purpose |
|---|---|
| GET `/api/users/me/timer/` | Current timer or `null` |
| POST `W/projects/{project_id}/issues/{issue_id}/timer/` | Start; saves a running one first |
| POST `/api/users/me/timer/stop/` | Save |
| DELETE `/api/users/me/timer/{timer_id}/` | Discard |

Stop body: `{"timer_id", "duration"?, "description"?, "is_billable"?, "date"?, "issue_id"?}` → `{"entry", "already_stopped", "was_capped"}`. If saving is refused, 409 `timer_blocked` with `reason` (one of the codes above) and the kept `timer`. Starting returns 201 `{"timer", "saved_entry", "was_capped"}` and starting again on the same item changes nothing. Work-item details in a timer are null if the person can no longer open the item.

## Timesheets

| Method and path | Purpose |
|---|---|
| GET `W/timesheets/me/?week=YYYY-MM-DD` | Own week; created if missing |
| GET `W/timesheets/{id}/` | Any permitted viewer |
| PUT `W/timesheets/{id}/cells/` | `{"issue_id", "date", "total"}`; `total: "0"` clears the timesheet entry |
| POST `W/timesheets/{id}/rows/` | `{"reference"}`: link, identifier or ID |
| DELETE `W/timesheets/{id}/rows/{issue_id}/` | Only without hours, else 400 `below_other_entries` |
| GET `W/time-tracking/work-items/?search=` | Suggestions for Add row (FR-020) |
| POST `W/timesheets/{id}/import/` | Multipart CSV; see [files.md](./files.md) |

Detail contains `id, member_id, week_start, status, version, route {approver_id, basis}, totals, rows[], other_projects[], rejection_reason, is_self_approved, permissions`. Each row has work item display fields and `days[7]` with `total`, `other_minutes` and `entries`. `other_projects` holds only `date`, `minutes` and `is_billable`. Rows keep the order in which their items came into the week. A row whose item its owner can no longer open has hours but null details.

References: links must match this instance's web address and this workspace, else `foreign_link` (decided from the text alone). Everything else that does not resolve gives 404.

## Submission and approval

| Method and path | Body |
|---|---|
| POST `W/timesheets/{id}/submit/` | – |
| GET `W/timesheets/approvals/` | Weeks routed to the caller; all submitted weeks for admins. Includes `version`, totals, entries by project, `changed_after_submission` |
| POST `W/timesheets/{id}/approve/` | `{"version"}` |
| POST `W/timesheets/approve/` | `{"items": [{"id", "version"}]}`, at most 100 |
| POST `W/timesheets/{id}/reject/` | `{"reason"}` |
| POST `W/timesheets/{id}/reopen/` | – |
| GET `W/timesheets/{id}/activities/` | |
| GET, POST `W/timesheets/{id}/comments/` | `{"comment"}` |

Rejecting answers `{"id", "status"}`, because the week may no longer be visible to the caller. A stale version gives 409 `timesheet_changed` with the current detail in `timesheet`. Bulk approval always returns 200 with `results: [{"id", "status": "approved" | "failed", "code"?}]`; each week has its own transaction.

## Deletion impact

| Method and path | Response |
|---|---|
| GET `W/projects/{project_id}/time-impact/` | `{"approved_minutes", "unapproved_minutes", "people"}` |
| POST `W/projects/{project_id}/issues/time-impact/` with `{"issue_ids"}` | Same, including sub-work-items |

Only for people who may delete the target. The seven existing delete endpoints gain 409 `approved_time_exists` with `time_url` and `work_items` (at most 10, only ones the caller can open).

## Rates (finance)

| Method and path | Purpose |
|---|---|
| GET `W/time-tracking/people/` | People with profile and current rates |
| GET `W/time-tracking/people/{user_id}/` | One person, as in the list |
| PATCH `W/time-tracking/people/{user_id}/` | `is_paid_hourly`; `is_billing_manager` (admins only) |
| GET, POST `W/time-tracking/people/{user_id}/rates/` | |
| PATCH, DELETE `W/time-tracking/rates/{id}/` | |
| GET `W/time-tracking/audit-log/` | |

## Reports

| Method and path | Purpose |
|---|---|
| GET, POST `W/time-reports/` | List (built-in and saved, with name and creator); create |
| GET, PATCH, DELETE `W/time-reports/{id or built-in key}/` | Definition |
| POST `W/time-reports/{id}/copy/` | Save a copy |
| GET `W/time-reports/{id or key}/data/` | Open |
| POST `W/time-reports/preview/` | Data for an unsaved definition |

```json
{
  "as_of": "2026-12-25T09:30:00Z", "is_limited": true, "group_by": ["project"],
  "rows": [{"keys": [{"id": "…", "label": "Website"}], "minutes": 5400, "billable_minutes": 4800, "approved_minutes": 3000}],
  "total": {"minutes": 5400, "billable_minutes": 4800, "approved_minutes": 3000},
  "has_overlapping_groups": false
}
```

The list is a plain array: built-in reports, whose `name` is their key, then saved ones. A report has `available_clients`, `can_edit` and `hidden_filter_count`. Data also has `from` and `to`. `?sort=` on data and preview takes `minutes`, `billable_minutes`, `approved_minutes` and, for finance viewers, `value`, `cost` or `margin`, with `-` for the largest first; anything else is `invalid_definition`. Preview takes an optional `report_id`, whose hidden filters then still apply; copy takes an optional `name`. A key with `id` and `label` null stands for "no client" or "no label".

Finance viewers also get `money: [{"currency", "value", "cost", "margin", "is_incomplete"}]` per row and total. Built-in keys: `utilization-by-person`, `hours-by-project`, `profitability-by-project` (404 for non-finance viewers). Definitions omit names the viewer may not see and report `hidden_filter_count`; PATCH preserves hidden filters. A viewer who can see none of the projects gets empty rows, not an error.

## Exports (finance)

| Method and path | Purpose |
|---|---|
| GET, POST `W/time-exports/` | List; run (202) |
| GET `W/time-exports/{id}/` | Status, counts, files, sent state |
| GET `W/time-exports/{id}/files/{file_id}/` | Streams the file; `Content-Disposition: attachment`, `Cache-Control: no-store` |
| POST `W/time-exports/{id}/mark-sent/` | `{"confirm": true}` |

A sent export keeps `status: "ready"` and has `sent_at` and `sent_by_id`.

## Calendar (owner)

| Method and path | Purpose |
|---|---|
| GET, PUT, DELETE `W/calendar-feed/` | PUT `{"url"}`; response has `host`, never the address |
| POST `W/calendar-feed/sync/`, `W/calendar-feed/resume/` | |
| GET `W/calendar-suggestions/?week=` | |
| POST `W/calendar-suggestions/{id}/convert/` | `{"issue_id"?, "duration"?, "include_title"?}`; `include_title` defaults to false. Repeating returns the same entry |

GET answers `null` when no calendar is connected. With calendar suggestions off for the workspace, connecting, syncing, resuming and converting are 404, suggestions are empty, and a feed can still be seen and removed.

`sync_too_soon` (429): syncing is possible once a minute, and connecting and resuming together five times in ten minutes, per person.

Feed response: `status, host, last_synced_at, failure {code, message, response_status?, response_excerpt?}`.

## Settings

| Method and path | Who |
|---|---|
| GET, PATCH `W/time-tracking/settings/` | Workspace admin. Read-only `allowed_internal_servers` on self-managed |
| GET `W/time-tracking/me/` | Anyone: `{"is_finance_viewer", "is_workspace_admin", "pending_approvals", "is_calendar_enabled"}` about the caller |
| GET, PATCH `W/projects/{project_id}/time-settings/` | Project members read; admins write `client_name`, `is_billable_default`. Response also has `can_edit` |
| PATCH `W/projects/{project_id}/` | Existing; `is_time_tracking_enabled` |
| GET `W/projects/` | Existing; items gain `is_time_tracking_enabled` |
| PATCH `/api/instances/configurations/` | Existing; `IS_TIME_TRACKING_ENABLED`, `CALENDAR_ALLOWED_INTERNAL_SERVERS` |
