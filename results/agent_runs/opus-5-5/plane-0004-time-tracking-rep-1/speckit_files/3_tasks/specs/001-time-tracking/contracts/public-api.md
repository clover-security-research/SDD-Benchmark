# Contract: Public API v1 — Time entries (FR-013)

**Base**: `/api/v1/workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/time-entries/`
**Auth**: `X-API-Key` (existing `APIKeyAuthentication`, existing rate limits).
**Module**: `apps/api/plane/api/views/time_entry.py` and `plane/api/serializers/time_entry.py`, documented with drf-spectacular like the other v1 endpoints.

All rules are enforced by the same service as the web app (`plane/utils/time_tracking/entries.py`). Permissions, locking, validation, the daily cap, the visibility-as-404 rule and rate privacy are identical. Error codes are the same as in [app-api.md](./app-api.md#common-rules).

## Endpoints

| Method | Path | Notes |
|--------|------|-------|
| `GET` | `…/time-entries/` | Cursor-paginated (existing `BasePaginator`), newest first. Filters: `member_id`, `date_from`, `date_to` |
| `POST` | `…/time-entries/` | Creates with `source = "api"`, always |
| `GET` | `…/time-entries/{entry_id}/` | |
| `PATCH` | `…/time-entries/{entry_id}/` | |
| `DELETE` | `…/time-entries/{entry_id}/` | |

## Schemas

**TimeEntry (response)**

```jsonc
{
  "id": "uuid", "work_item": "uuid", "project": "uuid", "workspace": "uuid",
  "member": "uuid", "date": "2026-12-08", "minutes": 90,
  "description": "string", "is_billable": true,
  "source": "timer|manual|timesheet|calendar|api", "status": "open|approved",
  "created_by": "uuid", "created_at": "ISO", "updated_at": "ISO",
  // present only when the API key's user is a workspace admin or billing manager:
  "value": "150.00", "currency": "EUR"
}
```

**TimeEntryCreate / TimeEntryUpdate (request)**

```jsonc
{ "date": "2026-12-08",          // required on create
  "minutes": 90,                 // 1..1440, required on create
  "description": "string ≤ 2000",
  "is_billable": true,           // default: project.is_billable_by_default
  "member": "uuid" }             // optional; project admin only (on behalf)
```

`source`, `status`, `timesheet`, `created_by` and money fields are read-only. If a client sends them, they are ignored.

## Status codes

`200`/`201`/`204` on success. `400` for validation errors. `403` for role failures. `404` for a missing or not-visible work item, project or entry. `409` for `week_locked`. `422` for `time_tracking_disabled` and `daily_limit_exceeded`. `404` for every path when the instance flag is off.

## Compatibility

The endpoints are additive. Existing project responses gain `client_name` and `is_billable_by_default`; `is_time_tracking_enabled` is already exposed. The deprecated `/issues/` prefix is **not** extended: time entries exist only under `/work-items/`.
