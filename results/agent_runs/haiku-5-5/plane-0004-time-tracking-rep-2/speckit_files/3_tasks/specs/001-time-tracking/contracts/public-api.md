# Contract: Public API (time tracking, for desktop timers)

**Consumer**: external clients with a personal API token (the desktop timer described in US1 scenario 8). **Implemented in**: `apps/api/plane/api/urls/time_tracking.py` and `apps/api/plane/api/views/time_tracking.py`, using the same services as the internal app API (R-02, FR-011).

**Base path**: `/api/v1/workspaces/{workspaceSlug}/` (public API convention). Authenticated with the existing personal API token mechanism. Returns `404` when `TIME_TRACKING_ENABLED` is off (FR-059).

## Rules

- The same rules as the UI apply: ownership, timesheet lock, project setting (US1 scenario 8, FR-011). The public API is a thin wrapper over the internal services; there are no separate rules.
- **Money**: no money fields are returned to anyone who is not a billing manager or workspace admin (SC-007, R-06). API tokens do not grant money access on their own.
- **Errors** use the same error codes as `app-api.md`.

## Endpoints

### `POST /projects/{projectId}/work-items/{workItemId}/time-entries/`
Creates an entry. `source` is set to `api`. Body: `{entry_date, duration | duration_minutes, description?, is_billable?}`.
- `201`: entry.
- `403 TIME_TRACKING_DISABLED` when the project's time tracking is off, and nothing is saved (US1 scenario 7, FR-003).
- `400 INVALID_DURATION` outside 1 to 1,440 minutes.
- `403 TIMESHEET_APPROVED_LOCKED` in an approved week.

### `GET /projects/{projectId}/work-items/{workItemId}/time-entries/`
Lists entries, newest first. Same money rule.

### `PATCH /time-entries/{entryId}/` and `DELETE /time-entries/{entryId}/`
Same rules as create. Owner, project admin, or workspace admin only (FR-005 to FR-007).

### `POST /timer/start/` · `POST /timer/stop/` · `GET /timer/`
Optional for desktop timers. Same semantics as `app-api.md` (first stop wins, one running timer per person).

## Compatibility

- Additive to the existing public API. No existing response changes.
- The `source` value `api` is recorded on every entry created here (FR-001, FR-017).
- Any change to a field name or error code in this file requires a matching update to `app-api.md` and is treated as a breaking change to desktop timer clients.
