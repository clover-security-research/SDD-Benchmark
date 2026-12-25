# Contract: Automation API (`X-Api-Key`)

Base: `/api/v1/workspaces/{slug}/`. Views extend `plane.api.views.base.BaseAPIView`. They call the same service functions as the web app, so roles, transitions, error codes and row redaction are identical to [app-api.md](./app-api.md). Access is that of the token's user at the time of the request.

| Method and path | Same rules as the app's |
|---|---|
| `GET, POST releases/` | list, create |
| `GET, PATCH releases/{id}/` | detail, update |
| `POST releases/{id}/items/` | Accepts `issue_ids` or `identifiers` (up to 500). Returns the `resolve` result with an `added` list |
| `PATCH, DELETE releases/{id}/items/{item_id}/` | item placement, targeting, removal |
| `PATCH releases/{id}/items/{item_id}/note/` | note edit |
| `POST, PATCH, DELETE releases/{id}/sections/…` | sections |
| `GET releases/{id}/rendered/` | rendered notes |
| `POST releases/{id}/submit/`, `approve/`, `send-back/`, `withdraw-approval/`, `schedule/`, `unschedule/`, `publish/`, `archive/` | review and publishing |
| `GET releases/{id}/activity/` | activity |
| `GET, PUT projects/{project_id}/issues/{issue_id}/release-note/` | work-item note |

**Not offered here**: changelog settings, keys, secrets, audiences management, approvers, subscribers, widget preview, image upload. Request and response bodies of API-key calls are stored in `APIActivityLog`, so secrets and email addresses must not pass through this API.

Endpoints are documented with `drf-spectacular` decorators like the existing ones. A parity test runs the same permission and transition cases against both APIs (compare `tests/contract/api/test_api_permission_parity.py`).
