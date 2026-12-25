# Contract: Public API

API-key authenticated (`X-Api-Key`), in `plane.api`, documented with `drf-spectacular` like the other v1 endpoints. `P` = `/api/v1/workspaces/{slug}`.

| Method and path | Purpose |
|---|---|
| `GET P/worklogs/?from=&to=&project_id=` | The key owner's own entries |
| `GET P/projects/{project_id}/work-items/{issue_id}/worklogs/` | All entries on an item the key owner can open |
| `POST P/projects/{project_id}/work-items/{issue_id}/worklogs/` | Create |
| `GET`/`PATCH`/`DELETE P/worklogs/{id}/` | One entry |

## Entry

```json
{
  "id": "uuid", "issue": "uuid", "project": "uuid", "user": "uuid",
  "date": "2026-12-21", "duration_minutes": 90, "description": "",
  "is_billable": true, "source": "api", "is_locked": false,
  "created_at": "…", "updated_at": "…"
}
```

- Same rules, error codes and body format as the [web API](./web-api.md), through the same `plane.utils.time_tracking` functions.
- Created entries always have source `api`.
- Guests can create entries. The usual v1 permission classes refuse guest `POST`, so these endpoints use their own.
- An item the caller cannot open gives 404, as elsewhere in v1.
- No response contains rates, amounts or a billing-manager flag, even for rate viewers.
- Timers, approval, reports, exports and calendars are not exposed.
- Existing v1 deletion of work items, intake items and projects can return 409 `approved_time_exists`.
