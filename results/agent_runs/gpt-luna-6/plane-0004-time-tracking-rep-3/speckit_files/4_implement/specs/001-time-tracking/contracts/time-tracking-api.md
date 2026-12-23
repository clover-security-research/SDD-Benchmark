# Time Tracking API Contract

This document describes the planned REST interface. Product routes use the existing authenticated `/api/` application API and workspace/project permission conventions. Integration routes use the existing authenticated `/api/v1/` API. The server derives workspace, project, actor, role, and financial permissions from authentication and route-scoped records; clients must not be allowed to widen those scopes in request bodies.

All request/response bodies are JSON unless noted. UUIDs are canonical UUID strings; dates are ISO `YYYY-MM-DD`; timestamps are ISO 8601 with offset; durations are integer minutes in responses. List endpoints use the repository's established pagination envelope. Unknown fields are rejected or ignored consistently with existing DRF serializers, but never treated as authorization inputs.

## Authentication and Common Errors

- Product routes: authenticated Plane session, with workspace membership and project membership where applicable.
- Integration routes: existing API token authentication and token permissions.
- `400` invalid input, duration, range, or transition; `401` unauthenticated; `403` authenticated but unauthorized; `404` object not in route workspace/project; `409` concurrent timer/sheet or invalid state conflict; `429` calendar sync throttle; `423` approved/export-locked record.
- Financial response fields (`rates`, `billable_value`, `cost`, `margin`) are omitted entirely for non-admin/non-billing-manager viewers.
- Calendar feed credentials and authenticated feed URLs are never returned. Feed creation/update responses include only normalized host and sync metadata.

## Work Item Entries and Totals

### `GET /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`

Lists entries newest first and returns logged minutes, the existing estimate when available, remaining minutes, and each row's owner, date, duration, source, billable flag, description, and sheet approval status. Entry visibility follows work-item visibility. Financial values are permission-gated.

### `POST /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`

Creates an entry and ensures the corresponding personal week and work-item row exist.

```json
{
  "person": "optional UUID; omitted means authenticated user",
  "entry_date": "2026-12-22",
  "duration": {"unit": "minutes", "value": 45},
  "description": "Review and debugging",
  "is_billable": true,
  "source": "manual",
  "idempotency_key": "optional integration request key"
}
```

Supported manual duration units are `minutes`, `decimal_hours`, and `hours_minutes` (`hours` plus `minutes`). Normalize and round server-side. Source is one of `manual`, `timer`, `timesheet`, `calendar`, `integration`; ordinary clients cannot claim a privileged source.

### `PATCH|DELETE /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/{entry_id}/`

Update or delete an unapproved entry only. Owner edits own entries; project admins may edit entries for people in their project. Approved entries return `423`. Create, update, and delete write issue activity.

## Timer

- `GET /api/workspaces/{slug}/time-tracking/timer/` returns the caller's current timer (or `null`).
- `POST /api/workspaces/{slug}/time-tracking/timer/start/` accepts `{ "project_id": "UUID", "issue_id": "UUID", "is_billable": true }`. It transactionally stops and saves the previous running timer before starting the new one.
- `POST /api/workspaces/{slug}/time-tracking/timer/stop/` stops the running timer and returns an editable stopped timer; it does not create a normal entry until save.
- `POST /api/workspaces/{slug}/time-tracking/timer/{timer_id}/save/` accepts `{ "duration_minutes": 45, "entry_date": "2026-12-22", "description": "...", "is_billable": true }` and returns the created entry.
- `DELETE /api/workspaces/{slug}/time-tracking/timer/{timer_id}/` discards a stopped unsaved timer. Starting a timer when another is running is serialized and must never leave two active timers.

## Weekly Timesheets and Approval

- `GET /api/workspaces/{slug}/time-sheets/{week_start}/` reads/creates the caller's Monday-start week. Query may include `person_id` only for authorized workspace/project admins. Response has day columns in the person's timezone, retained rows, entries, totals, status, current approver, and activity.
- `POST /api/workspaces/{slug}/time-sheets/{week_start}/rows/` accepts `{ "issue_reference": "UUID, identifier, or Plane URL" }` and resolves the issue using the same resolver as CSV import.
- `DELETE /api/workspaces/{slug}/time-sheets/{week_start}/rows/{row_id}/` removes an empty row; reject removal while it has entries unless the caller explicitly removes the entries first.
- `PUT /api/workspaces/{slug}/time-sheets/{week_start}/cells/` accepts a batch of `{ "row_id": "UUID", "date": "YYYY-MM-DD", "duration_minutes": 60, "description": "optional" }` cell changes. It is idempotent by a client operation key and returns canonical entry rows/totals.
- `POST /api/workspaces/{slug}/time-sheets/{week_start}/submit/` calculates and returns the approver before submission when requested with `{ "preview": true }`; otherwise records submission, activity, and notification. A zero-hour week is valid.
- `POST /api/workspaces/{slug}/time-sheets/{week_start}/approve/` approves one week; `POST /api/workspaces/{slug}/time-sheets/bulk-approve/` accepts `{ "week_ids": ["UUID"] }` and processes each week independently.
- `POST /api/workspaces/{slug}/time-sheets/{week_start}/reject/` requires `{ "reason": "..." }` and returns the week to draft.
- `POST /api/workspaces/{slug}/time-sheets/{week_start}/comments/` adds a visible activity comment.
- `POST /api/workspaces/{slug}/time-sheets/{week_start}/reopen/` is workspace-admin-only and fails if any sent export snapshot references the sheet.
- `POST /api/workspaces/{slug}/time-sheets/import/` accepts a CSV file, week start, and mapping metadata. It returns row-level resolution/import results; invalid rows do not silently map to another issue.

## Calendar Suggestions

- `GET|PUT|DELETE /api/workspaces/{slug}/time-tracking/calendar-feed/` manages the caller's one feed. `PUT` accepts `{ "url": "https://calendar.example/feed.ics" }`; the response contains `host`, `last_synced_at`, and health state only.
- `POST /api/workspaces/{slug}/time-tracking/calendar-feed/sync/` requests a sync and returns `429` when the one-minute limit has not elapsed.
- `GET /api/workspaces/{slug}/time-tracking/calendar-suggestions/?week_start=YYYY-MM-DD` lists timed, busy suggestions for current/previous weeks.
- `POST /api/workspaces/{slug}/time-tracking/calendar-suggestions/{suggestion_id}/convert/` accepts `{ "issue_id": "UUID", "is_billable": true, "description": "optional" }`; repeated conversion returns the existing entry.
- `POST /api/workspaces/{slug}/time-tracking/calendar-suggestions/{suggestion_id}/dismiss/` dismisses a suggestion.

## Settings and Rates

- `GET|PATCH /api/workspaces/{slug}/settings/time-tracking/` reads/updates default approver, rounding, calendar toggle, and allowlisted calendar hosts. Admin-only mutation.
- `PATCH /api/workspaces/{slug}/projects/{project_id}/settings/time-tracking/` updates the existing project enabled flag, client name, and default billable flag. Project-admin-only mutation.
- `GET|POST /api/workspaces/{slug}/time-tracking/member-rates/` and `PATCH|DELETE /api/workspaces/{slug}/time-tracking/member-rates/{rate_id}/` manage a person's effective-dated default bill/cost rate. Billing manager or workspace admin only.
- `GET|POST /api/workspaces/{slug}/projects/{project_id}/time-tracking/bill-rates/` and `PATCH|DELETE /api/workspaces/{slug}/projects/{project_id}/time-tracking/bill-rates/{rate_id}/` manage effective-dated bill overrides.
- `PUT|DELETE /api/workspaces/{slug}/members/{member_id}/billing-manager/` grants/removes access. Workspace admin only.
- `GET` rate-list responses must not be exposed to users without financial permission. Reject negative rates, invalid currency, duplicate effective-from dates, or conflicting project/member currency for an effective period.

## Reports and Exports

- `POST /api/workspaces/{slug}/time-reports/query/` accepts a bounded `{ "date_from", "date_to", "group_by", "filters", "columns" }` definition. Dimensions include project, person, client, week, and label; filters include project, person, billable, and approval status. Server allowlists all fields and scopes data before aggregation.
- `GET|POST /api/workspaces/{slug}/time-reports/` lists/creates saved definitions; `GET|PATCH|DELETE /api/workspaces/{slug}/time-reports/{report_id}/` reads/updates/deletes definitions. Sharing is authenticated and viewer-scoped.
- `POST /api/workspaces/{slug}/time-exports/` accepts `{ "kind": "billing|payout", "month": "YYYY-MM", "project_id": "optional UUID", "client": "optional name", "format": "csv|xero_csv" }`; returns queued export ID. Only approved entries are selected at generation time.
- `GET /api/workspaces/{slug}/time-exports/{export_id}/` returns state and currency file metadata. `POST /api/workspaces/{slug}/time-exports/{export_id}/sent/` marks a completed export as sent and records actor/time. Download authorization is admin/billing-manager-only.

Report query responses are permission-specific and may be cached no more than ten minutes. Export generation does not reuse cached report results. Mixed-currency runs return one file record per currency, without conversion.

## Integration API

Expose the equivalent entry create/read/update/delete operations under `/api/v1/workspaces/{slug}/time-entries/` and `/api/v1/workspaces/{slug}/time-entries/{entry_id}/`, authenticated with the repository API token mechanism. Require project/workspace scope in every query. Default `person` to the token actor; cross-person writes require project-admin authorization. Enforce project tracking, approved-sheet locks, and idempotency exactly as the product API. Integration responses omit all rate-derived fields unless the token actor is a billing manager or workspace admin.
