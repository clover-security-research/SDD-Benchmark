# Contract: Internal app API (time tracking)

**Consumer**: `apps/web` (the Next.js web app). **Implemented in**: `apps/api/plane/app/urls/time_tracking.py` and `apps/api/plane/app/views/time_tracking/`.

**Base path**: `/api/workspaces/{workspaceSlug}/time/` (the path convention for internal app routes). Every endpoint requires an authenticated session and returns `404` when `TIME_TRACKING_ENABLED` is off (FR-059).

## Conventions

- **Money visibility**: `bill_rate`, `cost_rate`, `value`, `cost`, `margin`, `value_total`, `cost_total` and `margin_total` appear **only** for billing managers and workspace admins. For everyone else the keys are absent (not null). This is the SC-007 rule (R-06).
- **Durations**: request bodies accept `duration` as a string (`"1h 30m"`, `"1.5"`, `"90m"`) or as integer `duration_minutes`. Responses always return `duration_minutes` and `duration_display` (`"1h 30m"`).
- **Errors**: `{"error_code": "<CODE>", "error_message": "<human text>"}` with the HTTP status. Codes used here: `TIME_TRACKING_DISABLED`, `TIMESHEET_APPROVED_LOCKED`, `NOT_ALLOWED`, `INVALID_DURATION`, `WORK_ITEM_NOT_FOUND`, `REASON_REQUIRED`, `NO_TIMER_RUNNING`, `CALENDAR_SYNC_TOO_SOON`, `CALENDAR_PAUSED`, `EXPORT_LOCKED_WEEK`, `REOPEN_BLOCKED_BY_EXPORT`, `ADDRESS_NOT_PERMITTED`, `DELETE_BLOCKED_APPROVED_TIME`, `CELL_BELOW_RECORDED_TIME`.
- **Pagination**: list endpoints use the repo's cursor pagination.

---

## Time entries (work item)

### `GET /work-items/{workItemId}/time-entries/`
Lists entries newest first (FR-008, US1 scenario 3). Returns `totals` with `logged_minutes`, `estimate_minutes` (only when the project uses estimates), `remaining_minutes`. Adds `value_total` for money viewers.
- Allowed: anyone who can open the work item.
- Money keys: included only for billing managers and workspace admins.

### `POST /work-items/{workItemId}/time-entries/`
Creates an entry with `entry_date`, `duration` (or `duration_minutes`), `description`, `is_billable`, `source="manual"`.
- `201`: entry.
- `403 TIME_TRACKING_DISABLED` when the project has time tracking off (FR-003).
- `400 INVALID_DURATION` outside 1 to 1,440 minutes (Edge case).
- `403 TIMESHEET_APPROVED_LOCKED` when the containing week is approved (FR-038).
- Members and guests may only log for themselves; project admins may log for others (FR-005, FR-006).

### `PATCH /time-entries/{entryId}/` and `DELETE /time-entries/{entryId}/`
Same rules as create (FR-007). Refused in approved weeks with `TIMESHEET_APPROVED_LOCKED` for everyone, including the approver and the author (FR-038, US3 scenario 8).

---

## Timer

### `GET /timer/`
Returns the caller's running timer or `null`: `{work_item, project, started_at, elapsed_seconds, is_billable, description}`. Used by the workspace header (US1 scenario 4).

### `POST /timer/start/`
Body: `{work_item_id, description?, is_billable?}`.
- Starting a timer on another work item stops and saves the current one in the same transaction (FR-002, US1 scenario 2).
- `201`: the new timer. Response includes `stopped_entry` when one was saved.

### `POST /timer/stop/`
Body: `{}`. Saves the timer as one or more entries (split at local midnight, rounded). Returns the entries.
- `409 NO_TIMER_RUNNING` when no timer exists (first stop wins; Edge case).

### `POST /timer/discard/`
Removes the timer without saving. Optional, for an "Discard" control.

---

## Timesheets (weekly grid)

### `GET /timesheets/current/?week_start=YYYY-MM-DD`
Returns the week for the caller, creating it on first open (FR-012, US2 scenario 1). Fields: `timesheet` (status, `approver` display name, `approver_is_fallback`), `rows` (each with work item identifier, title, state, priority, project, cell hours per day), `totals`. Updates `last_timesheet_opened_at` on the calendar feed when one exists.

### `POST /timesheets/{timesheetId}/rows/`
Body: `{reference}` where `reference` is a work-item link, identifier (`PROJ-123`), or ID (FR-014).
- `201`: the row.
- `404 WORK_ITEM_NOT_FOUND`: "Work item not found or not accessible" (US2 scenario 4). Also used for links from another workspace (Edge case).
- Rows persist without hours (FR-015).

### `DELETE /timesheets/{timesheetId}/rows/{rowId}/`
Removes a row. Does not delete entries. Refused in approved weeks.

### `PUT /timesheets/{timesheetId}/cells/`
Body: `{work_item_id, entry_date, total}` where `total` is a duration string or hours (`"2"`).
- Sets the total for that work item and day and records the difference as a `timesheet` entry (FR-016, US2 scenario 5).
- `409 CELL_BELOW_RECORDED_TIME` when `total` is lower than the sum of timer and manual entries in the cell. The cell is unchanged (US2 scenario 6).

### `POST /timesheets/{timesheetId}/import/`
Multipart CSV upload. Columns: `work_item_reference`, `date`, `hours`, `description` (Assumptions: CSV import). Returns per-row results: `{row, status: "ok" | "error", error_message?}`. Unresolved rows do not block the rest (FR-018, US2 scenario 9).

### `GET /work-items/search/?q=...`
Returns recent work items the caller was assigned, created, commented on, or logged time on in the last 30 days (FR-020).

---

## Submit, approve, reject, reopen

### `GET /timesheets/{timesheetId}/submit-preview/`
Returns `{approver: {id, display_name}, approver_is_fallback, minutes_by_project}` so the dialog can show "Goes to: Ana Ruiz" before submitting (FR-031, US3 scenario 1).

### `POST /timesheets/{timesheetId}/submit/`
Zero hours allowed (US3 scenario 2). Moves to `submitted`, fixes the approver, notifies the approver in-app and by email (FR-032). Refused with `NOT_ALLOWED` when already `submitted` or `approved` (Edge case).

### `POST /timesheets/{timesheetId}/approve/`
Allowed to the approver and workspace admins only (FR-035). Moves to `approved`, records approver and time, locks entries (FR-037, FR-038).

### `POST /timesheets/approve-selected/`
Body: `{timesheet_ids: [...]}`. Approves each separately. Response: `{results: [{timesheet_id, status: "approved" | "failed", error_message?}]}`. A failure on one week does not stop the others (FR-036, US3 scenario 7).

### `POST /timesheets/{timesheetId}/reject/`
Body: `{reason}`. `400 REASON_REQUIRED` when empty (US3 scenario 6). Moves to `draft`, notifies the author with the reason (FR-035).

### `POST /timesheets/{timesheetId}/reopen/`
Workspace admins only. `409 REOPEN_BLOCKED_BY_EXPORT` when an export marked as sent includes this week; the message names the export (US3 scenario 10, FR-039).

### `GET /timesheets/{timesheetId}/activity/` and `POST /timesheets/{timesheetId}/comments/`
Week activity (FR-055). Approvers can comment (FR-034).

### `GET /approvals/?status=submitted`
Queue for **Time → Approvals**, grouped by person with totals and entries by project. Each card includes billable hours. Money keys only for billing managers and workspace admins.

---

## Calendar

### `GET /calendar/feed/`
Returns `{connected, host, last_success_at, last_attempt_at, last_failure_status, last_failure_excerpt, is_paused, next_sync_allowed_at}`. The full URL is never returned (FR-021).

### `PUT /calendar/feed/`
Body: `{ics_url}`. Validates, encrypts (`encrypt_data`), stores the host, runs a first read.
- `400 ADDRESS_NOT_PERMITTED` when the host resolves to a private address and is not allowlisted (FR-028).
- Failed reads still store the status and excerpt; the response returns them so the panel can show them (FR-025).

### `POST /calendar/feed/sync/`
Sync now. Resumes a paused feed and resets the failure count (Assumptions).
- `429 CALENDAR_SYNC_TOO_SOON` with `next_sync_allowed_at` when pressed within one minute (FR-022, US4 scenario 7).

### `DELETE /calendar/feed/`
Disconnect: removes the stored URL and unconverted suggestions, keeps converted entries (FR-027).

### `GET /calendar/suggestions/?week=YYYY-MM-DD`
Suggestions for the current and previous week, with `work_item` pre-filled when found (FR-023, FR-024).

### `POST /calendar/suggestions/{suggestionId}/convert/`
Body: `{work_item_id}` if not pre-filled. Creates a `TimeEntry` with `source="calendar"` and the event's duration and date. The suggestion becomes `converted` (US4 scenario 3).

---

## Rates (billing managers and workspace admins only)

### `GET /settings/rates/`
Rate card, with the per-person default and project overrides. Any other caller gets `403 NOT_ALLOWED` (FR-043, US5 scenario 4).

### `POST /settings/rates/`
Body: `{user_id, project_id?, bill_rate?, cost_rate?, currency, effective_from}`. `project_id` with `bill_rate` creates an override (FR-041, FR-042).

### `PATCH /settings/rates/{rateId}/` and `DELETE /settings/rates/{rateId}/`
Same restriction.

### `GET /settings/time-tracking/` and `PATCH /settings/time-tracking/`
Workspace settings: default approver, calendar suggestions on or off, rounding, calendar allowlist (FR-057). Workspace admins only.

---

## Reports

### `GET /reports/built-in/{reportKey}/?date_from=&date_to=&group_by=&filters=`
`reportKey` is one of `utilization-by-person`, `hours-by-project`, `profitability-by-project`. Columns: `hours`, `billable_hours`, `approved_hours`, and for money viewers also `value`, `cost`, `margin` (FR-047). Results are cached for 10 minutes per viewer scope (R-09).

### `POST /reports/custom/`
Runs a custom report from a definition with date range, grouping (`project`, `person`, `client`, `week`, `label`) and filters (`project`, `person`, `billable`, `approval_status`) (FR-046).

### `GET /reports/saved/` and `POST /reports/saved/`
List and create saved reports. Every member sees them within their project scope (FR-049).

### `GET /reports/saved/{reportId}/`
Returns the same figures for everyone who has workspace access, scoped by project (FR-048, US6 scenario 8). Link: `/{workspace}/time/reports/{reportId}`.

---

## Exports (billing managers and workspace admins only)

### `POST /exports/`
Body: `{kind: "billing" | "payout", format, scope_client?, scope_project?, period_month, currency?}`.
- `202`: export `queued`. Generated asynchronously (FR-053).
- `403 NOT_ALLOWED` for members and guests (US7 scenario 7).

### `GET /exports/` and `GET /exports/{exportId}/`
List and detail, including `status`, `requested_by`, `requested_at`, `summary` (weeks excluded as submitted or draft, Edge case), `link_expires_at`.

### `POST /exports/{exportId}/mark-sent/`
Marks the export as sent. Records `marked_sent_at` and `marked_sent_by`. The weeks it contains cannot be reopened afterwards (FR-054, US7 scenario 6).

The file itself is delivered by a time-limited link in an email to `requested_by`, not by this API (FR-053).
