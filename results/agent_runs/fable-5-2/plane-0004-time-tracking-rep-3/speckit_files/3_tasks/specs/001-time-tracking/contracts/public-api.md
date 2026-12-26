# Contract: Public API v1 (API-key authenticated)

**Feature**: `001-time-tracking` | Consumed by external timer applications (FR-010) | Implemented in `apps/api/plane/api/views/time_entry.py`, serializers in `apps/api/plane/api/serializers/time_entry.py`, routes in `apps/api/plane/api/urls/time_entry.py`, documented with drf-spectacular like the other public routes.

Base path: `/api/v1/workspaces/{slug}/`. Authentication, throttling and request logging are the existing ones (`X-Api-Key`, `ApiKeyRateThrottle`, `APITokenLogMiddleware`).

## Rules

1. The acting person is the owner of the API key. A body containing `user`, `logged_by`, `source`, `approval_state`, `timesheet`, `workspace` or `project` is rejected with `400`; these are never taken from input. On-behalf logging is not available here.
2. Every entry created here has `source = "api"`.
3. All rules of the product apply through the same service: access to the work item, instance and project switches, rounding, 1–1,440 minutes, 24 h per day, approved weeks locked.
4. A work item is addressed by its id in the path or by `work_item` (id or identifier such as `KF-142`) in the body. Whatever cannot be resolved for the key's owner in `{slug}` answers `404 {"error": "Not found", "code": "NOT_FOUND"}` — the same for missing, other workspace and not accessible.
5. Responses never contain rates, values, costs or amounts, for any caller.
6. Only the key owner's own entries are listed by the workspace-level route.

## Routes

| Method & path | Behaviour |
|---|---|
| `GET projects/{project_id}/work-items/{work_item_id}/time-entries/` | Entries on a work item the caller can open, newest first, paginated like other v1 lists |
| `POST projects/{project_id}/work-items/{work_item_id}/time-entries/` | Create. Body: `minutes` or `duration`, `date`, `description?`, `is_billable?` |
| `GET time-entries/?date_from=&date_to=` | The caller's own entries in the workspace |
| `POST time-entries/` | Create with `work_item` reference in the body |
| `GET time-entries/{entry_id}/` | The caller's own entry |
| `PATCH time-entries/{entry_id}/` | Change `minutes`/`duration`, `date`, `description`, `is_billable`, `work_item` |
| `DELETE time-entries/{entry_id}/` | Delete |

## Entry representation

```json
{
  "id": "uuid",
  "work_item": "uuid",
  "project": "uuid",
  "user": "uuid",
  "date": "2027-03-01",
  "minutes": 90,
  "description": "string",
  "is_billable": true,
  "source": "api",
  "approval_state": "draft",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

## Errors

Same codes as the web-app API ([app-api.md](./app-api.md)): `NOT_FOUND` 404, `TIME_TRACKING_DISABLED` 403, `WEEK_LOCKED` 409, `DAY_LIMIT_EXCEEDED` 400, `INVALID_DURATION` 400. When the instance switch is off every route answers 404.

## Existing routes that change

`DELETE projects/{project_id}/work-items/{work_item_id}/` and `DELETE projects/{project_id}/` answer `409 HAS_APPROVED_TIME` when approved time exists (FR-031).
