# Contract: Gitea Apps REST API

**Base**: `/api/v1`. Shapes follow the GitHub Apps API where one exists (R-15). Every request and response body is a struct in `modules/structs/app.go` and is listed in `routers/api/v1/swagger/` (`docs/guidelines-backend.md`).

## Authentication

| Caller | Header | Accepted by |
|--------|--------|-------------|
| App (JWT) | `Authorization: Bearer <app-jwt>` | `/app/...` routes only |
| Installation token | `Authorization: token <installation-token>` or `Authorization: Bearer <installation-token>` | Regular API routes, limited to the token's scope and repositories |
| Installation token over Git, LFS, packages | HTTP Basic, username `x-access-token`, password the installation token | Git over HTTP, LFS, package registry |

**App JWT claims**: `iss` = App ID (decimal string), `iat`, `exp` (no more than 10 minutes after `iat`). Signed with `RS256` using one of the app's active keys (FR-006). A `kid` header is not required; the verifier tries each active key.

## App routes (JWT)

### `GET /app`

Returns the app. **200** with the app object: `id`, `slug`, `name`, `description`, `owner`, `bot_login` (`<slug>-bot`, displayed as `<slug>[bot]`), `permissions`, `events`, `html_url`.

### `GET /app/installations`

Lists installations of the calling app only (FR-007). Paginated with `page` and `limit`; sets `X-Total-Count` (`docs/guidelines-backend.md`). **200**.

### `GET /app/installations/{installation_id}`

**200** with the installation: `id`, `account`, `repository_selection`, `permissions`, `events`, `suspended_at`. **404** if the installation belongs to another app.

### `POST /app/installations/{installation_id}/access_tokens`

Creates an installation token (FR-008 to FR-011). Optional body:

- `repositories`: list of repository names, must be a subset of the installation's repositories
- `permissions`: map of permission name to `read` or `write`, must be a subset of the installation's computed permissions

**201** with `token`, `expires_at` (at most one hour ahead), `permissions`, `repository_selection`, `repositories`.

Errors:

- **404**: installation not found or belongs to another app
- **403**: installation suspended, or app suspended by a site administrator (FR-014, FR-020)
- **422**: a repository or permission is outside the installation (FR-010, spec User Story 3 scenario 5)

## Installation token routes

### `DELETE /installation/token`

Revokes the token used to call it (FR-013). **204**. Later use of the token returns **401**.

## Check runs (repository API)

### `POST /repos/{owner}/{repo}/check-runs`

Body: `name`, `head_sha`, `status` (`queued`, `in_progress`, `completed`), `conclusion` (required when `completed`: `success`, `neutral`, `skipped`, `failure`, `action_required`, `cancelled`, `timed_out`), `details_url`. Stored as a commit status whose context is `name`. **201** with the commit status. **422** for an unknown status or conclusion. Requires the commit status scope, so an installation token needs `commit_statuses: write`.

## Error model

Errors use the existing `#/responses/error` shape (`docs/guidelines-backend.md`). A refused JWT (wrong key, expired, `exp` too far, unknown key) returns **401** with no detail about which check failed, to avoid leaking key state.

## Web routes (owner actions, not API in v1)

These are server-rendered forms with CSRF protection (R-15):

- App: create, edit, keys (create, delete), delete, manifest confirmation
- Installation: install (selection), change selection, suspend, unsuspend, uninstall, mark updates as seen
- Site administration: suspend and unsuspend an app instance-wide
- User settings: list and revoke authorized apps
