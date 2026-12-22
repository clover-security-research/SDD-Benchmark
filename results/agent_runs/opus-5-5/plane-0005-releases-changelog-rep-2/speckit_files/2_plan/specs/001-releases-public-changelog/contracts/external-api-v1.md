# Contract: External API v1 (workspace API keys)

Base: `/api/v1/workspaces/{slug}/` — `apps/api/plane/api/urls/release.py`, views in `apps/api/plane/api/views/release.py`, serializers in `apps/api/plane/api/serializers/release.py`, documented with drf-spectacular like the other v1 endpoints.

Auth: `X-API-Key` (existing `APIKeyAuthentication`, `ApiKeyRateThrottle`). Every endpoint applies the **same** rules as the in-app API for the key's user (FR-046): workspace role, owner/editor checks, paste/ID resolution limited to items that user can view, self-review refusal, publish gating. Activity rows are written with `via = "api"`.

| Method & path | Mirrors in-app endpoint |
|---|---|
| `GET releases/` | list (same filters) |
| `POST releases/` | create |
| `GET releases/{id}/` | detail |
| `PATCH releases/{id}/` | update name/version/target date/intro |
| `GET releases/{id}/items/` | list items |
| `POST releases/{id}/items/` | add by `issue_ids` (≤ 500) |
| `POST releases/{id}/items/paste/` | add by identifiers/links (≤ 500), uniform `not_found_or_not_accessible` |
| `DELETE releases/{id}/items/{item_id}/` | remove (refused after publish) |
| `POST releases/{id}/submit/` | submit |
| `POST releases/{id}/approve/`, `send-back/` | review (refused on own/edited releases) |
| `POST releases/{id}/publish/`, `schedule/`, `unschedule/` | publishing |

Request/response bodies are identical to [app-api.md](./app-api.md). Changelog settings, widget key and identify secret are **not** exposed through API keys.
