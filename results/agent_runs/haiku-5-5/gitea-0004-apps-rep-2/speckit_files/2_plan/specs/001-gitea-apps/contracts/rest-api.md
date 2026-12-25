# Contract: REST API for Gitea Apps

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

Paths follow the existing API v1 under `/api/v1`, using GitHub-style names as
`docs/guidelines-backend.md` asks. Each route is documented with go-swagger comments
and gets request and response structs in `modules/structs/`, registered in
`routers/api/v1/swagger/` (FR-038). Status codes follow the method rules in the same
guide.

## Authentication per surface

| Surface | Accepted credential | Refused |
|---|---|---|
| App-level (`/app/...`) | App JWT signed with an active app key (R3) | Basic, session, personal access tokens, installation tokens |
| Installation-level (repository and REST API) | Installation token (`Authorization: token <t>`, R4) | Other apps' tokens |
| User-level | Personal access token or OAuth2 token, unchanged | None new |

An app JWT is valid for at most 10 minutes; 60 seconds of clock skew is allowed. The
`iss` claim must equal the app ID in the path or context. A key that is not active for
that app is refused immediately (FR-004, FR-006).

## App-level endpoints (app JWT)

| Method and path | Purpose | Success |
|---|---|---|
| `GET /app` | Current app: slug, name, permissions, events, bot login | 200 |
| `GET /app/installations` | Installations of this app, paginated, with `X-Total-Count` | 200 |
| `GET /app/installations/{installation_id}` | One installation (must belong to this app) | 200 |
| `POST /app/installations/{installation_id}/access_tokens` | Issue an installation token; body may narrow `repositories` and `permissions` | 201 |

Revocation uses the installation token itself, so it is listed with the installation
surface below, not here.

| Method and path | Purpose | Success |
|---|---|---|
| `DELETE /installation/token` | Revoke the calling installation token (installation token auth, FR-011) | 204 |

**Token request body** (narrowing only, FR-009):

- `repositories`: optional list of repository names within the selection. Omitted means
  the whole selection.
- `permissions`: optional map of category → level. Each level must be less than or
  equal to the computed set. Any widening is refused.

**Token response** (201): `token`, `expires_at` (at most one hour after issue),
`permissions`, `repository_selection` (`all` or `selected`), `repositories` (narrowed
list when given).

**Refusals**:

- Installation belongs to another app → 404, so existence is not revealed (edge case).
- Permission not granted → 422 naming the category.
- Installation suspended, or app suspended → 403 with a message naming the owner
  suspension or the instance suspension.

## Installation-level behavior

Every REST, Git over HTTP, LFS and package request with an installation token is limited
to the repositories and permissions the token carries (FR-010, SC-004). A repository
outside the selection is answered as if it did not exist (404), matching the spec's
"as if the repository did not exist for the bot" (User Story 2, scenario 3).

## Installation management (user and organization owners)

| Method and path | Purpose | Success |
|---|---|---|
| `GET /user/installations` and `GET /orgs/{org}/installations` | Installations on the account, with app and selection | 200 |
| `POST /orgs/{org}/installations` (also user-scoped) | Install an app with `repository_selection` = `all` or `selected` and `repository_ids` | 201 |
| `PATCH /installations/{installation_id}` | Change the repository selection (FR-014) | 200 |
| `PUT /installations/{installation_id}/suspended` | Suspend | 204 |
| `DELETE /installations/{installation_id}/suspended` | Unsuspend | 204 |
| `DELETE /installations/{installation_id}` | Uninstall (FR-016) | 204 |

**Install rules**: `repository_selection` is required (FR-013). A private app can only be
installed on its owner's account, and the request is refused otherwise (FR-012, User
Story 1, scenario 5).

## App management

Web forms are the primary surface for registration, key management and settings. The
REST endpoints below are for automation.

| Method and path | Purpose | Success |
|---|---|---|
| `POST /user/apps` and `POST /orgs/{org}/apps` | Register an app (FR-001, FR-002) | 201 |
| `PATCH /apps/{slug}` | Update settings (FR-002, FR-027) | 200 |
| `DELETE /apps/{slug}` | Delete the app and its installations | 204 |
| `POST /apps/{slug}/keys` | Generate a key; private part returned once (FR-003) | 201 |
| `DELETE /apps/{slug}/keys/{fingerprint}` | Delete a key at once (FR-004) | 204 |

Registering an app over the limit returns 422 and names the limit (edge case). Audit
events are recorded for each call (FR-036).

## Errors

Errors use the existing `error` response. Messages name the setting or permission that
caused them and never echo credentials, keys or token values.

## Pagination and totals

List endpoints support `page` and `limit`, and set `X-Total-Count` through
`ctx.SetTotalCountHeader(...)` (`docs/guidelines-backend.md`).
