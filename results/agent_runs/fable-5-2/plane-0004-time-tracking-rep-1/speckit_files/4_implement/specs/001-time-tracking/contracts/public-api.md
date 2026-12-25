# Contract: Public API (`/api/v1/…`)

**Feature**: `001-time-tracking` | API-key routes (`X-Api-Key`) for external client applications (FR-012), registered in `apps/api/plane/api/urls/time_entry.py` and documented in the OpenAPI schema like the existing public routes.

The caller is the person the API key belongs to. Every rule in [app-api.md](./app-api.md) "Rules common to every route" applies unchanged, because these views call the same entries module, the same access function and the same serializer selection as the web application. The existing API-key rate limit applies.

## Routes

Prefix: `/api/v1/workspaces/<slug>/`.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `projects/<project_id>/work-items/<work_item_id>/time-entries/` | Entries of a work item the caller can open |
| POST | same | Create an entry |
| GET | `projects/<project_id>/work-items/<work_item_id>/time-entries/<entry_id>/` | One entry |
| PATCH | same | Change an entry |
| DELETE | same | Delete an entry |
| GET | `time-entries/?date_from=&date_to=` | The caller's own entries across projects, paginated |

## Request body (POST, PATCH)

```json
{
  "date": "2026-12-21",
  "duration": "1h 30m",
  "description": "Pairing",
  "is_billable": true,
  "user_id": "uuid"
}
```

- `duration_minutes` (integer) may be sent instead of `duration`.
- `user_id` is optional and, when it is not the caller, requires the project-admin right (FR-005).
- `origin`, `is_approved`, `timesheet`, `week_start` and any other system-set field are rejected with `400 unknown_field`. Entries created here always have origin `external` (FR-002).

## Response body

The entry object of [app-api.md](./app-api.md). `value` and `unpriced` are present only when the key's owner is a workspace admin or billing manager at the time of the request.

## Errors

Same codes as the web application API. In particular:

- `404 work_item_not_found` for a work item that does not exist or that the key's owner cannot open, with identical bodies.
- `403 time_tracking_disabled` when the project's switch is off; client applications can rely on this code.
- `409 timesheet_approved` when the entry's week, or the week it would move to, is approved.
- `404 time_tracking_unavailable` when the instance switch is off.

## Not offered in v1

Timers, timesheets, approval, rates, reports, exports and calendar feeds are not exposed through the public API.
