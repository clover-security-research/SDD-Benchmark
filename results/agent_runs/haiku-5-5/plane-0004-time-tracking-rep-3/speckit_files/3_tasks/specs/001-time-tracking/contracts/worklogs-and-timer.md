# Contract: Worklogs, Running Timer and Work-Item Time Tab

**Feature**: [../spec.md](../spec.md) | **Data**: [../data-model.md](../data-model.md) | **Errors**: [errors-and-visibility.md](./errors-and-visibility.md)

Path prefixes follow the repo: in-app routes live under `/api/workspaces/<slug>/`, and public routes under `/api/v1/workspaces/<slug>/` (`plane/urls.py`). All in-app endpoints require an authenticated session; public endpoints require an API token (`plane/api/middleware/api_authentication.py`).

## Permission summary

| Action | Who may act |
|---|---|
| Read entries and totals on a work item | Anyone who can open the work item, including guests on their projects (FR-008, US1 scenario 7) |
| Log time on a work item | Project member or guest of the work item's project, for themselves (FR-004, FR-055); project admin, for anyone in the project (FR-004) |
| Edit or delete an entry | Author until its week is approved; project admin for entries in their project, until approved (FR-005, FR-004) |
| Start, stop or read own running timer | The owning person only |

Every refusal uses the error shape in [errors-and-visibility.md](./errors-and-visibility.md). Refusals never reveal data the caller cannot see (FR-056).

## Work-item time endpoints (in-app)

### List entries and totals

`GET /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`

Query: `cursor` (pagination, the repo's standard cursor paginator).

200 response:

```json
{
  "entries": [
    {
      "id": "uuid",
      "user": {"id": "uuid", "display_name": "string", "avatar_url": "string|null"},
      "entry_date": "2026-12-21",
      "duration_minutes": 90,
      "description": "string",
      "is_billable": true,
      "source": "timer | manual | timesheet | calendar | api",
      "approval_status": "draft | submitted | approved",
      "value": "present only for rate viewers (see below)"
    }
  ],
  "totals": {
    "logged_minutes": 540,
    "billable_minutes": 420,
    "estimate_minutes": "number|null (only where the project uses estimates)",
    "remaining_minutes": "number|null (only where the project uses estimates)"
  },
  "next_cursor": "string|null"
}
```

- Ordered newest first (FR-007).
- Member and guest responses **must not contain** `value`, `bill_rate`, `cost`, `cost_rate` or `margin` (FR-043, SC-007). Rate viewers receive `value` per entry (US6 scenario 6).
- `estimate_minutes` and `remaining_minutes` are `null` for projects that do not use estimates (spec Assumption on time estimates).

### Create entry (manual)

`POST /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`

```json
{
  "entry_date": "2026-12-21",
  "duration": "1h 30m | 1.5 | 90m",
  "description": "string (≤ 2000)",
  "is_billable": true,
  "user_id": "uuid (optional; only project admins may set a user other than themselves)"
}
```

- `duration` is parsed by `durations.py` (FR-009). Accepted forms: `Xh Ym`, `Xh`, `Ym`, decimal hours (`1.5`), or minutes with `m` (`90m`). Zero, negative or unreadable values are refused.
- Stored minutes: whole minutes in [1, 1440], then rounded per workspace setting (FR-010).
- `is_billable` defaults to `project.billable_by_default` when omitted.
- Refusals: project time tracking disabled → 409 `TIME_TRACKING_DISABLED` with message "time tracking is disabled for this project" (FR-003). Week approved → 409 `WEEK_LOCKED` (FR-036). Over 1440 minutes → 422 `DURATION_TOO_LONG` (asks to split).
- Success: 201 with the entry (same shape as list items). Writes `IssueActivity` (R-13).

### Edit entry

`PATCH /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/{entry_id}/`

Accepts `entry_date`, `duration`, `description`, `is_billable`. Same validation. Refused with `WEEK_LOCKED` when approved. Moving an entry's date into a different week re-assigns its `timesheet` and is refused if the target week is approved. Writes an activity row (US1 scenario 6).

### Delete entry

`DELETE /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/{entry_id}/`

204. Refused with `WEEK_LOCKED` when approved. Writes an activity row.

## Running timer endpoints (in-app)

All routes are per person; no `user_id` parameter exists. The timer is visible to the owner on any workspace page (US5 scenario 1).

### Read own timer

`GET /api/workspaces/{slug}/time-tracking/timer/`

```json
{ "running": false }
```
or
```json
{
  "running": true,
  "issue": {"id": "uuid", "identifier": "KF-142", "name": "string", "project_id": "uuid"},
  "started_at": "2026-12-24T09:00:00Z",
  "elapsed_seconds": 1234
}
```

### Start timer

`POST /api/workspaces/{slug}/time-tracking/timer/start/`

```json
{ "issue_id": "uuid", "project_id": "uuid" }
```

- Atomic: if a timer runs on another work item, that timer is stopped and saved first (FR-002, US1 scenario 2). Response includes `stopped_entry` when that happened.
- Refused with `TIME_TRACKING_DISABLED` when the project has it off (FR-003), or `PERMISSION_DENIED` when the person cannot log there.
- Start is allowed even when the current week is already approved. A timer always starts "now", and the week lock is applied when it stops (see Stop timer below), so an approved week never receives a running timer's time.

### Stop timer

`POST /api/workspaces/{slug}/time-tracking/timer/stop/`

200 with the saved entry (the stop form opens with the duration editable, US1 scenario 1; the client sends a PATCH for changes):

```json
{ "entry": { "...": "same shape as entry list items" } }
```

- "First stop wins": a second stop finds no row and returns 409 `NOTHING_RUNNING`, creating no entry (FR-002, US5 scenario 3).
- If the stop would land in an approved week, returns 409 `WEEK_LOCKED`, keeps the time as a `draft` entry in the person's current open week, and returns that entry with `kept_as_draft: true` (US5 scenario 4). The timer row is removed in the same transaction.

## Public API parity (`/api/v1/`)

The same service functions back these routes, so an existing desktop timer can log time with the same rules (FR-006, D-19).

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/` | Same response as in-app, without any money key for non-rate viewers |
| `POST` | `/api/v1/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/` | `source` is forced to `api` |
| `PATCH` / `DELETE` | `.../time-entries/{entry_id}/` | Same lock rule |
| `POST` | `/api/v1/workspaces/{slug}/time-tracking/timer/start/` and `/stop/` | Same semantics as in-app timer |

## Parity and visibility rules (tested)

- Every endpoint above is covered by a contract test that asserts: (a) member response has no money keys; (b) billing manager response has `value` per entry; (c) the refusal shape for disabled project, locked week and no permission; (d) `assert_week_editable` is invoked on the write path (asserted through the service call, not by reading code).
- The public API response for the same entry equals the in-app response apart from `source` being `api` when created through the public API.
