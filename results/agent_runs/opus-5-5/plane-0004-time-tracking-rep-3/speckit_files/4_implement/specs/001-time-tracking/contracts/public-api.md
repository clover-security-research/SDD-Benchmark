# Contract: Public API v1 — Time entries (FR-006)

**Feature**: `001-time-tracking` | Base: `/api/v1/` | Auth: `X-API-Key` (`plane/api/middleware/api_authentication.py::APIKeyAuthentication`),
acting **as the token's user**. Views live in `apps/api/plane/api/views/time_entry.py` and URLs in `apps/api/plane/api/urls/time_entry.py`, included
from `plane/api/urls/__init__.py`. Documented with drf-spectacular decorators in the same style as `plane/api/views/issue.py`.

Every route is registered under both the `issues` and the `work-items` prefix, matching `plane/api/urls/work_item.py`.

| Method & path | Behaviour |
|---|---|
| `GET workspaces/<slug>/projects/<project_id>/work-items/<issue_id>/time-entries/` | Paginated (cursor, `per_page`), newest first. Same visibility as the Time tab |
| `POST workspaces/<slug>/projects/<project_id>/work-items/<issue_id>/time-entries/` | Create. `source` is always `api` |
| `GET workspaces/<slug>/time-entries/<entry_id>/` | Owner, project admin of entry's project, or anyone who can open the work item |
| `PATCH workspaces/<slug>/time-entries/<entry_id>/` | Owner or project admin (same project, current member) |
| `DELETE workspaces/<slug>/time-entries/<entry_id>/` | Owner or project admin |
| `GET workspaces/<slug>/time-entries/?person_id=&project_id=&from=&to=` | The caller's own entries by default; `person_id` of others only for project admins (limited to their projects) and workspace admins |

Request body (create/update):

```json
{
  "duration_minutes": 90,            // or "duration": "1h 30m"
  "date": "2027-03-01",
  "description": "string ≤ 2000",
  "is_billable": true,               // default: project's Billable by default
  "person_id": "uuid"                // optional; project admin only, person must be a current project member
}
```

Response: the `TimeEntry` shape from [app-api.md §1](./app-api.md). The money key `value` appears only when the token user is a workspace admin or
billing manager.

Errors (see [errors-and-permissions.md](./errors-and-permissions.md)): `400 invalid_duration`, `400 description_too_long`,
`404 work_item_not_found`, `409 time_tracking_disabled`, `409 timesheet_locked`, `403 forbidden_for_person`, `404 feature_disabled`.

Rate limiting: the existing API key throttles (`plane/throttles`) apply unchanged.

The public API does not expose timesheets, approvals, rates, reports or exports in v1 (spec FR-006 covers entries only).
