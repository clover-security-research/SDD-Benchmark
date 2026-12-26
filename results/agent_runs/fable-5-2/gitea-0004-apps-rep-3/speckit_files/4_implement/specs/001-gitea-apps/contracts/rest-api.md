# Contract: REST API (`/api/v1`)

Paths and field names follow the GitHub Apps REST API where an equivalent exists. All endpoints return 404 when `[apps] ENABLED = false`. Error bodies use the existing `#/responses/error` shape. Swagger comments and `modules/structs` types are added for every endpoint.

## Credentials

| Credential | How it is sent | Accepted by |
|---|---|---|
| App assertion | `Authorization: Bearer <RS256 JWT>` | only the **App** endpoints below |
| Installation token (`gtis_…`) | `Authorization: Bearer|token <token>`, or as the basic-auth password for Git, LFS and package clients | **Installation** endpoints, repository endpoints, Git HTTP, LFS, package registry |
| User-acting token | `Authorization: Bearer <token>` | **User** endpoints, repository endpoints, Git HTTP, LFS, package registry |

App assertion claims: `iss` = App ID (string or number), `iat`, `exp`; `exp − iat` at most 600 s; 60 s clock skew tolerated; signed RS256 with one of the app's active keys. Every rejected assertion gets the same `401` response.

An app credential used on any endpoint not listed in this document or under `/repos/{owner}/{repo}/…`, `GET /orgs/{org}/members`, `GET /orgs/{org}/public_members`, `/packages/{owner}/…` gets `403`. Personal tokens, sessions and other credentials get `401`/`403` on the App and Installation endpoints.

## App endpoints (app assertion)

### `GET /app`

`200` → `App`

```json
{
  "id": 12, "slug": "releasedesk", "name": "ReleaseDesk", "client_id": "…",
  "owner": { "…": "User" }, "description": "…", "external_url": "https://…", "html_url": "https://gitea.example/-/apps/releasedesk",
  "permissions": { "metadata": "read", "contents": "read", "releases": "write" },
  "events": ["release"], "public": true, "installations_count": 3,
  "created_at": "…", "updated_at": "…"
}
```

### `GET /app/installations`

Paginated (`page`, `limit`, `X-Total-Count`). `200` → `[Installation]`, only installations of the calling app.

### `GET /app/installations/{installation_id}`

`200` → `Installation`; `404` if it does not exist **or belongs to another app**.

```json
{
  "id": 7, "app_id": 12, "app_slug": "releasedesk",
  "account": { "…": "User or Organization" },
  "repository_selection": "selected",
  "permissions": { "metadata": "read", "releases": "write" },
  "events": ["release"],
  "suspended_at": null, "suspended_by": null,
  "html_url": "https://gitea.example/org/halvard/settings/installations/7",
  "created_at": "…", "updated_at": "…"
}
```

`permissions` and `events` are the effective values (approved by the account's owners and still requested by the app).

### `POST /app/installations/{installation_id}/access_tokens`

Request body (all optional):

```json
{ "repositories": ["billing-api"], "repository_ids": [41], "permissions": { "releases": "read" } }
```

`201` → `InstallationToken`

```json
{
  "token": "gtis_…", "expires_at": "2026-12-25T13:00:00Z",
  "permissions": { "metadata": "read", "releases": "read" },
  "repository_selection": "selected",
  "repositories": [ { "…": "Repository" } ]
}
```

| Status | When |
|---|---|
| `404` | installation unknown or of another app |
| `403` | installation or app suspended |
| `422` | a named repository does not exist or is outside the installation, or a requested permission is above the installation's effective permission (no partial token) |

`repositories` is returned only when the token was narrowed. The token value is never retrievable again.

## Installation endpoints (installation token)

### `GET /installation/repositories`

Paginated. `200` → `{ "total_count": 2, "repository_selection": "selected", "repositories": [Repository] }` — the repositories this token reaches.

### `DELETE /installation/token`

Revokes the token used for the request. `204`.

## User endpoints (user-acting token)

### `GET /user`

`200` → the user's public profile fields (`id`, `login`, `full_name`, `avatar_url`, `html_url`, …); no e-mail unless public, no settings.

### `GET /user/installations`

Paginated. `200` → `{ "total_count": n, "installations": [Installation] }` — non-suspended installations of this app on accounts where the user can access at least one covered repository.

### `GET /user/installations/{installation_id}/repositories`

Paginated. `200` → `{ "total_count": n, "repositories": [Repository] }` — covered repositories the user can also see. `404` if the installation is not in the list above.

## Manifest conversion (no credential)

### `POST /app-manifests/{code}/conversions`

`201`, `Cache-Control: no-store`:

```json
{
  "id": 12, "slug": "releasedesk", "name": "ReleaseDesk", "owner": { "…": "User" },
  "client_id": "…", "client_secret": "gto_…", "webhook_secret": "…", "pem": "-----BEGIN RSA PRIVATE KEY-----…",
  "html_url": "…", "permissions": { }, "events": [ ]
}
```

`404` when the code is unknown, already used or older than ten minutes; the response is the same in all three cases.

## Public app information (any signed-in credential)

### `GET /apps/{slug}`

`200` → `App` without `installations_count` for a public app, or for a private app when the caller is its owner; `404` otherwise.

## Changes to existing responses

| Object | Change |
|---|---|
| `Issue`, `Comment`, `Release`, `PullReview` | optional `performed_via_app: { id, slug, name }` when created with a user-acting token |
| `User` | bot accounts appear with `login: "<slug>[bot]"` and the existing bot type |
| OAuth2 application endpoints | an app's built-in OAuth2 application is not listed and cannot be edited or deleted there |
| Branch protection options | `push_whitelist_usernames`, `merge_whitelist_usernames` and the bypass list accept `<slug>[bot]` of an app whose installation covers the repository; other app bots give `422` |

## OAuth2 endpoints used for user-acting tokens (unchanged paths)

`GET /login/oauth/authorize` (`client_id`, `redirect_uri` = a registered callback address, `response_type=code`, `state`, optional PKCE), `POST /login/oauth/access_token` (`grant_type=authorization_code` or `refresh_token`). For an app's client: requested scopes are ignored, `expires_in` is `[apps] USER_TOKEN_LIFETIME` (default 28800), the refresh token is valid 30 days.
