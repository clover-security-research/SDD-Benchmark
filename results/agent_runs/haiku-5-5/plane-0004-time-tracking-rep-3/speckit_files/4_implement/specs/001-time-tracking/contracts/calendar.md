# Contract: Calendar Feed and Suggestions

**Feature**: [../spec.md](../spec.md) | **Data**: [../data-model.md](../data-model.md) | **Research**: R-4, R-5, R-6

Base path: `/api/workspaces/{slug}/time-tracking/calendar/`. Every endpoint acts on the caller's own feed in this workspace (FR-019: one feed per person per workspace). There is no way to read another person's feed or suggestions.

## Panel state

`GET /api/workspaces/{slug}/time-tracking/calendar/`

```json
{
  "suggestions_enabled": true,
  "connected": true,
  "host": "calendar.example.com",
  "last_synced_at": "2026-12-24T09:15:00Z",
  "last_attempt_at": "2026-12-24T09:15:00Z",
  "last_result": "ok | failed",
  "last_error": {
    "http_status": 403,
    "error_type": "string|null",
    "failed_at": "2026-12-24T09:15:00Z",
    "response_excerpt": "first 2048 bytes of the response body, decoded as UTF-8 with replacement"
  },
  "consecutive_failures": 0,
  "is_paused": false,
  "sync_available_at": "2026-12-24T09:16:00Z"
}
```

- The full address is **never** returned (FR-020, US4 scenario 10). Only `host` is shown.
- `last_error` is present only when `last_result` is `failed` (FR-024). `response_excerpt` is present for HTTP failures and for "login page" style responses; it is capped at 2 KB (SC-010).
- `suggestions_enabled` is false when the workspace has turned suggestions off; in that case `connected` and the feed are not read and the panel shows that suggestions are off for the workspace (US9 scenario 3).
- `sync_available_at` is when "Sync now" is next allowed (FR-021).

## Connect

`PUT /api/workspaces/{slug}/time-tracking/calendar/feed/`

```json
{ "address": "https://.../calendar.ics" }
```

- Requires `suggestions_enabled`. Otherwise 409 `SUGGESTIONS_DISABLED`.
- Validation: must be `https` (or `http` only if the host is in the workspace allow-list); host resolved and checked with the SSRF rules (FR-026, R-5).
- Stores the address encrypted (R-6, FR-020). Stores `host`. Does one immediate read (US4 scenario 1: "Last synced" appears after the first read).
- Replacing an existing address: the old address is replaced and its unconverted suggestions are removed.
- Errors: `INVALID_ADDRESS` (422), `BLOCKED_HOST` (422, with message "this calendar host is on a private network and is not listed in workspace calendar servers"), `ENCRYPTION_FAILED` (500, logged; the address is not stored, research R-6).

## Sync now

`POST /api/workspaces/{slug}/time-tracking/calendar/feed/sync/`

- Refused with 429 `SYNC_TOO_SOON` when `last_attempt_at` is within the last 60 seconds. The response says the sync was not repeated and returns the current panel state (US4 scenario 6, FR-021).
- Otherwise the read runs synchronously with the 20-second limit and returns the panel state.

## Disconnect

`DELETE /api/workspaces/{slug}/time-tracking/calendar/feed/`

- Requires confirmation in the UI; the endpoint itself deletes the address and all unconverted suggestions (FR-027, US4 scenario 9). Returns 204.

## Suggestions

`GET /api/workspaces/{slug}/time-tracking/calendar/suggestions/?week_start=2026-12-21`

```json
{
  "suggestions": [
    {
      "id": "uuid",
      "entry_date": "2026-12-22",
      "starts_at": "2026-12-22T14:00:00Z",
      "title": "Sync KF-142",
      "duration_minutes": 30,
      "issue": {"id": "uuid", "identifier": "KF-142", "title": "string", "project_id": "uuid"},
      "needs_work_item": false
    }
  ]
}
```

- Covers the requested week; the default is the current week. Events from the previous week are included (FR-022).
- All-day and "free" (`TRANSP:TRANSPARENT`) events are never returned (FR-022, US4 scenario 3).
- `issue` is pre-filled when the title or description contains an identifier (FR-023). Otherwise `issue` is null and `needs_work_item` is true; the person chooses one at conversion.
- Suggestions for cancelled occurrences are not returned (spec edge case).
- A feed that returns a valid calendar with no events for the week returns an empty list, not an error (spec edge case).

Dismiss (addition beyond the spec, so a meeting that is not work can be cleared): `DELETE /api/workspaces/{slug}/time-tracking/calendar/suggestions/{suggestion_id}/` returns 204 and hides the suggestion without creating an entry.

Convert:

`POST /api/workspaces/{slug}/time-tracking/calendar/suggestions/{suggestion_id}/convert/`

```json
{ "issue_id": "uuid (required when the suggestion has no issue)", "is_billable": true }
```

- Creates a `TimeEntry` with `source=calendar`, `duration_minutes` from the suggestion, `entry_date` from the suggestion (US4 scenario 4).
- Sets `converted_entry`; the suggestion is no longer offered (US4 scenario 4).
- Refused with `WEEK_LOCKED` when the suggestion's week is approved (US3 scenario 10).
- Refused with `TIME_TRACKING_DISABLED` when the target project has it off.
- Response: 201 with the new entry.

Dismiss: `DELETE .../suggestions/{suggestion_id}/` removes the suggestion from the list without creating an entry. (Not in the spec; included because the panel needs a way to clear a meeting that is not work. Record as an addition.)

## Background reading

Scheduled by Celery beat (D-20, `bgtasks/time_tracking_calendar_task.py`):

- Every 15 minutes: read feeds whose owner opened the timesheet in the last 7 days (FR-021).
- On each read: parse ICS with the chosen parser (R-4); build suggestions for the current and previous week; cancelled occurrences set `is_cancelled`; disappearing events are removed from the list.
- On failure: increment `consecutive_failures`, store the failure fields (FR-024). At 10 consecutive failures set `is_paused` and notify the person in app and by email (FR-025, spec Assumption).
- Limits: 5 redirects, 20 seconds, 5 MB (FR-026). Exceeding 5 MB is a failure with `error_type = "too_large"`.

## Workspace settings used here

Set by workspace admins through the settings contract (see `rates-reports-exports.md`):

- `calendar_suggestions_enabled` (default true, FR-058)
- `calendar_allowed_hosts` (hostnames or CIDR ranges; used as `allowed_hosts` / `allowed_ips` in the fetch helper, R-5)
