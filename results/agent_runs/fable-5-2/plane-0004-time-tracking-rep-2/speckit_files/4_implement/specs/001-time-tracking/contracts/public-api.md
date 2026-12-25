# Contract: Public API v1 (API-token authenticated)

Base path: `/api/v1/workspaces/{slug}/` — served by `plane/api/urls/time_entry.py`, authenticated with `X-Api-Key` (`APIKeyAuthentication`), throttled by the existing `ApiKeyRateThrottle`, documented with drf-spectacular like the other v1 endpoints.

## Principles (FR-011, FR-017)

- A token acts as the user it belongs to. Every rule in [app-api.md](./app-api.md) and [access-matrix.md](./access-matrix.md) applies unchanged; the views call the same service functions as the application.
- `source` is always `api`; it cannot be supplied. `logged_by`, `timesheet` and approval state are read-only.
- `user` may be supplied on create only under the on-behalf rule (project admin, target is a member of that project).
- **No monetary field is returned by any v1 endpoint, for any token** (research B5). Rates, approvals, reports, exports, calendar feeds and settings are not offered on the public API in v1.
- Error bodies and codes are the same as the application API, including the single `work_item_not_found` answer for references that do not exist or cannot be opened, and `time_tracking_disabled`, `week_approved`, `daily_limit_exceeded`.

## Endpoints

| Method & path | Purpose |
|---|---|
| `GET projects/{project_id}/work-items/{work_item_id}/time-entries/` | Entries on a work item the token's user can open; cursor-paginated, newest first |
| `POST projects/{project_id}/work-items/{work_item_id}/time-entries/` | Create an entry |
| `GET projects/{project_id}/work-items/{work_item_id}/time-entries/{entry_id}/` | One entry |
| `PATCH projects/{project_id}/work-items/{work_item_id}/time-entries/{entry_id}/` | Edit (`duration` or `minutes`, `date`, `description`, `is_billable`) |
| `DELETE projects/{project_id}/work-items/{work_item_id}/time-entries/{entry_id}/` | Delete |
| `GET time-entries/?date_from=&date_to=` | The token user's own entries across projects (max range 93 days) |

The legacy `issues` path alias is added alongside `work-items`, as for the other v1 work-item sub-resources.

### Create

Request:

```json
{ "date": "2026-12-21", "minutes": 90, "description": "Pairing on import", "is_billable": true }
```

`duration` (text, e.g. `"1h 30m"`) may be sent instead of `minutes`. Either is rounded to the workspace increment.

Response `201`:

```json
{
  "id": "uuid", "work_item": "uuid", "project": "uuid", "workspace": "uuid",
  "user": "uuid", "logged_by": "uuid",
  "date": "2026-12-21", "minutes": 90, "description": "Pairing on import",
  "is_billable": true, "source": "api", "is_approved": false,
  "created_at": "…", "updated_at": "…"
}
```

### Status codes

| Code | Meaning |
|---|---|
| 200 / 201 / 204 | success |
| 400 | `validation_error`, `invalid_duration`, `daily_limit_exceeded` |
| 401 | missing or invalid token |
| 403 | `time_tracking_unavailable`, `time_tracking_disabled`, `not_allowed` |
| 404 | workspace, project, work item or entry not found **or not visible to the token's user** |
| 409 | `week_approved` |
| 429 | rate limit |
