# Contract: Public API v1 (`/api/v1/...`, API key auth)

**Feature**: `001-time-tracking` | Served by `apps/api/plane/api/views/time_entry.py`, routed in `apps/api/plane/api/urls/time_entry.py` (registered in `plane/api/urls/__init__.py`), and documented in the OpenAPI schema through the existing `plane/utils/openapi` helpers.

FR-007 requires exactly the same validation, access and locking rules as the app. Every endpoint calls the shared service functions in `plane/utils/time_tracking/entries.py`. Entries created here get `source="api"`.

## Endpoints

| Method & path | Who (API key owner) | Notes |
|---|---|---|
| `GET /api/v1/workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/time-entries/` | Can open the work item | Paginated with the existing cursor paginator, newest first. |
| `POST /api/v1/workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/time-entries/` | Self, or project admin for a project member | Body: `{date, duration_minutes, description?, is_billable?, owner_id?}` |
| `GET /api/v1/workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/time-entries/{entry_id}/` | Can open the work item | |
| `PATCH /api/v1/workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/time-entries/{entry_id}/` | Entry owner or project admin | Body: `{date?, duration_minutes?, description?, is_billable?, work_item_id?}` |
| `DELETE /api/v1/workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/time-entries/{entry_id}/` | Entry owner or project admin | Returns `204` |
| `GET /api/v1/workspaces/{slug}/time-entries/?date_from=&date_to=&project_id=&owner_id=` | Any member | Lists entries on work items the key owner can open. `owner_id` other than self needs a project admin role for those projects; otherwise those rows are filtered out. |

## Response body

This is the same as the app's hours-only `TimeEntry` ([app-api.md §2](./app-api.md)), with `work_item_id` in place of `issue_id`. **No money fields, for any caller** (research §R8).

## Errors

The error codes and shapes are identical to the app:

- `400 time_tracking_disabled`
- `400 validation_error`
- `403`
- `404 work_item_not_found`
- `409 timesheet_locked`

The existing `ApiKeyRateThrottle` applies. When the instance flag is off, every endpoint returns `404`.
