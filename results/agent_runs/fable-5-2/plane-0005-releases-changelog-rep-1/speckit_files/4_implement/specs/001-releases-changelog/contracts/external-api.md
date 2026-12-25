# Contract: External API (API token) — `/api/v1/`

For delivery pipelines (User Story 13, FR-068). Authentication is the existing `X-API-Key` header (`APIKeyAuthentication`), rate-limited by the existing `ApiKeyRateThrottle`.

## Principle

A token acts as its user. Every endpoint calls the same functions in `plane/utils/release/` as the app API, so the outcome for a token is the outcome that user would get in the app: a Guest's token, or a token whose user is not an active Member/Admin of the workspace, gets `404`; a Member who is neither owner nor editor of a release can read it but gets `403` on changes. A parity contract test exercises both routes with the same fixtures.

When the `releases` switch is off, every endpoint here answers `404`.

## Endpoints

All under `/api/v1/workspaces/{slug}/`.

| Method | Path | Purpose |
|---|---|---|
| GET | `releases/` | List. Same filters and ordering as the app API. |
| POST | `releases/` | Create: `name`, `version`, `target_date?`. The token's user becomes owner. `201`. |
| GET | `releases/{release_id}/` | Detail. |
| PATCH | `releases/{release_id}/` | `name`, `version`, `target_date` only. Version changes follow the workflow rules (patch-exemption withdrawal, approval reset). |
| GET | `releases/{release_id}/items/` | Rows (same allow-listed payload as the app API). |
| POST | `releases/{release_id}/items/` | Add: `issues: [uuid]` and/or `identifiers: ["WEB-412", …]` (≤ 500 in total), `acknowledge_visibility: true`. Response: `added`, `already_present`, `unresolved` — same semantics as paste. Items are recorded with `added_via = "api"`. |
| DELETE | `releases/{release_id}/items/{item_id}/` | Remove (not after publication). |

Release representation:

```text
{ "id", "name", "version", "version_parsed", "is_patch", "target_date", "status",
  "owner": uuid, "publish_at", "published_at", "public_url",
  "created_at", "updated_at" }
```

## Read-only and unavailable

- `status`, `owner`, approval and publication fields are read-only; unknown or read-only fields in a body are ignored, consistent with the existing v1 serializers.
- Submitting, approving, publishing, scheduling, archiving, people, sections, audiences and changelog settings are **not** offered on `/api/v1/` (spec assumption: those are done in the app).
- The work item's `release_note_html` is readable and writable on the existing v1 work-item endpoints, under the existing work-item permissions.

## Errors

| Case | Response |
|---|---|
| Feature off; user is a Guest or not a member; release not in workspace | `404` |
| Member without an editing role on the release | `403` |
| More than 500 entries | `400 {"error": "paste_limit_exceeded", "limit": 500}` |
| Missing `acknowledge_visibility` | `400` |
| Change not allowed in the release's state (e.g. removing an item from a published release) | `409` |
