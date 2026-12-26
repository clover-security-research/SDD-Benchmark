# Contract: Public API

`/api/v1/workspaces/{slug}/time-entries/`, in `apps/api/plane/api/views/time_entry.py`, `api/urls/time_entry.py` and `api/serializers/time_entry.py`. Existing `X-Api-Key` authentication, throttle, pagination and OpenAPI decorators. It calls the same service functions as the app API and has no rules of its own.

| Method and path | Notes |
|---|---|
| `GET /time-entries/` | own entries. Filters: `from`, `to`, `work_item`. With `work_item`, everyone's entries on that item if the caller can open it |
| `POST /time-entries/` | `{work_item, date, duration, description?, is_billable?, member?}` → 201; source `api` |
| `GET /time-entries/{id}/` | own entries, or entries on an item the caller can open |
| `PATCH /time-entries/{id}/` | same fields as POST; source does not change |
| `DELETE /time-entries/{id}/` | 204 |

**Entry**: `{id, work_item: {id, identifier} | null, member, date, duration_minutes, description, is_billable, source, is_locked, created_at, updated_at}`. For the caller's own entry on an item they can no longer open, `work_item` and `description` are null.

- `work_item` accepts a UUID, an identifier or a Plane link.
- `duration` accepts the text forms, or `duration_minutes` as a whole number. Sending both is refused.
- `source`, `timesheet`, `status`, `value`, `rate` and other unknown fields are ignored.
- `member` works for project admins only, under the same rules as the app.
- Error codes are those in [app-api.md](./app-api.md#conventions), with the same status codes.
- No money is ever returned, whatever the caller's role, because bodies are stored in the API activity log. Rates, reports, exports, approvals, timers and calendars are not available here.
