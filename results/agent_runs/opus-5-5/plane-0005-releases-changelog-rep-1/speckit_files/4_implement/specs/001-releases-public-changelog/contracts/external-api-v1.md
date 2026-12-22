# Contract: External API v1 (CI pipelines)

Base: `/api/v1/workspaces/{slug}/` · Auth: `X-API-Key` (existing `APIKeyAuthentication`, `ApiKeyRateThrottle`) · Actor: the token's user · Files: `apps/api/plane/api/urls/release.py`, `apps/api/plane/api/views/release.py`. Documented with `drf-spectacular` under the tag `Releases`.

Permissions and state rules call the same `plane/utils/releases/permissions.py` and `state.py` functions as the app API ([app-api.md](./app-api.md)). A parity test checks that each role × action gets the same decision on both surfaces (FR-057).

| Method & path | Body | Response |
|---|---|---|
| `GET releases/` | `status`, `version`, `cursor`, `per_page` | Paginated `Release[]` |
| `POST releases/` | `{name, version, target_date?}` | `201 Release` |
| `GET releases/{id}/` | — | `ReleaseDetail` |
| `PATCH releases/{id}/` | `{name?, version?, target_date?, intro_html?}` | `200 Release` |
| `POST releases/{id}/items/` | `{work_item_ids?: uuid[], identifiers?: string[] (≤ 500)}` | `200 {added, already_present, not_found}` |
| `DELETE releases/{id}/items/{item_id}/` | — | `204` |
| `PATCH releases/{id}/items/{item_id}/release-note/` | `{release_note_html}` | `200` |
| `POST releases/{id}/submit/` | — | `200 Release` |
| `POST releases/{id}/publish/` | — | `200 Release` / `403 approval_required` |
| `POST releases/{id}/schedule/` | `{publish_at_local, timezone}` | `200 Release` |
| `POST releases/{id}/unschedule/` | — | `200 Release` |

Approve and send-back are **not** in v1. A person has to do them in the app, so a pipeline token can't approve its own release. Errors use the shapes in the app API contract.

`Release = {id, name, version, version_parts|null, is_patch, slug, status, revision_status, owner_id, target_date, publish_at, publish_timezone, published_at, public_url|null, created_at, updated_at}`.
