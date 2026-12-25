# Contract: REST API

Base path `/api/v1`. Paths, bodies and status codes follow GitHub Apps; differences are listed at the end. Request and response structs go to `modules/structs/app.go` and are registered under `routers/api/v1/swagger`. Errors use the API's usual `{"message": "...", "url": "..."}` body. All endpoints return 404 when `[apps] ENABLED = false`.

## Authentication

| Credential | Sent as | Accepted on |
|---|---|---|
| Assertion | `Authorization: Bearer <JWT>` | `/app` and below, nowhere else |
| Installation token | `Authorization: Bearer gat_…` (or `token gat_…`; as basic-auth password for Git, LFS and packages) | routes listed for installation tokens in [permissions.md](permissions.md), never `/app…` |
| User token | `Authorization: Bearer <access token>` | routes listed for user tokens in [permissions.md](permissions.md), never `/app…` |

### Assertion

Header `{"alg":"RS256","typ":"JWT"}`, optionally `kid` = key fingerprint. Claims:

| Claim | Rule |
|---|---|
| `iss` | the App ID (number or string) or the client ID |
| `iat` | required; not more than 60 seconds in the future |
| `exp` | required; not more than 60 seconds in the past; `exp - iat` at most 600 |

Rejected with `401` and one generic message when: the algorithm is not RS256; the app does not exist or is suspended; no active key **of that app** verifies the signature (with `kid`: that key of that app); any time rule fails.

## App endpoints (assertion)

### `GET /app`

`200` → `App`

```json
{
  "id": 12,
  "slug": "releasedesk",
  "client_id": "…",
  "name": "ReleaseDesk",
  "description": "…",
  "external_url": "https://releasedesk.example",
  "html_url": "https://gitea.example/-/apps/releasedesk",
  "owner": { "…": "User" },
  "permissions": { "metadata": "read", "releases": "write" },
  "events": ["push", "release"],
  "installations_count": 3,
  "created_at": "…",
  "updated_at": "…"
}
```

No secret, key or webhook address is included.

### `GET /app/installations`

Query `page`, `limit`. `200` → `[]Installation`, `X-Total-Count`. Only the caller's installations.

### `GET /app/installations/{installation_id}`

`200` → `Installation`. `404` for an unknown ID **and** for another app's installation, with identical bodies.

```json
{
  "id": 77,
  "app_id": 12,
  "app_slug": "releasedesk",
  "account": { "…": "User" },
  "target_type": "Organization",
  "repository_selection": "selected",
  "permissions": { "metadata": "read", "releases": "write" },
  "events": ["push", "release"],
  "suspended_at": null,
  "suspended_by": null,
  "html_url": "https://gitea.example/org/halvard/settings/installations/77",
  "created_at": "…",
  "updated_at": "…"
}
```

`permissions` are the effective ones (minimum of declared and approved).

### `POST /app/installations/{installation_id}/access_tokens`

Body, all optional:

```json
{
  "repositories": ["billing-api"],
  "repository_ids": [431],
  "permissions": { "releases": "read" }
}
```

| Status | When |
|---|---|
| `201` → `InstallationToken` | issued |
| `404` | unknown installation or another app's (same body as above) |
| `403` | the installation is suspended |
| `422` | a repository that is not in the installation's selection (same message whether or not a repository of that name exists in the account), or a permission above the installation's effective one, or an unknown category or level |

```json
{
  "token": "gat_…",
  "expires_at": "2026-12-25T13:50:22Z",
  "permissions": { "metadata": "read", "releases": "read" },
  "repository_selection": "selected",
  "repositories": [ { "…": "Repository" } ]
}
```

`repositories` is present only when the request narrowed them. The token is not retrievable later. Each call is recorded in the audit log with installation, repository count and permissions.

## Installation endpoints (installation token)

### `GET /installation/repositories`

Query `page`, `limit`. `200`:

```json
{ "total_count": 12, "repository_selection": "selected", "repositories": [ { "…": "Repository" } ] }
```

Exactly the repositories the token reaches now (its fixed set, minus what has left the installation since).

### `DELETE /installation/token`

`204`; the token is deleted and refused from then on.

## User endpoints (user token)

### `GET /user`

The existing endpoint, unchanged. It is the only `/user` route a user token reaches besides the two below.

### `GET /user/installations`

Query `page`, `limit`. `200` → `{ "total_count": n, "installations": []Installation }`: active installations of the calling app that cover at least one repository the user can access, or are on the user's own account.

### `GET /user/installations/{installation_id}/repositories`

`200` → `{ "total_count": n, "repositories": []Repository }`: the covered repositories the user can access. `404` if the installation is not in the list above.

## Manifest exchange (no authentication)

### `POST /app-manifests/{code}/conversions`

| Status | When |
|---|---|
| `201` | first exchange within 10 minutes |
| `404` | unknown, already exchanged or expired code (one body for all three) |

```json
{
  "id": 12,
  "slug": "releasedesk",
  "name": "ReleaseDesk",
  "client_id": "…",
  "client_secret": "…",
  "webhook_secret": "…",
  "pem": "-----BEGIN RSA PRIVATE KEY-----\n…",
  "owner": { "…": "User" },
  "html_url": "https://gitea.example/-/apps/releasedesk",
  "permissions": { "…": "…" },
  "events": ["…"]
}
```

After the response the credentials no longer exist on the server.

## Existing endpoints with an app credential

- Repository, issue, pull request, release, status, package and member endpoints behave as documented, with the permission from [permissions.md](permissions.md). A route outside the table answers `403` with `"this endpoint is not available to app tokens"`.
- A private repository outside the credential's reach answers `404`, as for any caller without access.
- Content created with a user token gets `via_app` (`{id, slug, name}`) on `Issue`, `Comment`, `PullRequest` and `Release` responses.
- `POST /login/oauth/access_token` (authorization code and refresh) and `/login/oauth/userinfo` work for an app's client as for any OAuth2 application; `expires_in` is the app user-token lifetime.

## Differences from GitHub

| Difference | Reason |
|---|---|
| `kid` header is honoured when present | spec FR-017 ("the key it names") |
| `releases` is its own category | Gitea has a separate releases unit |
| Token prefix `gat_` | Gitea prefix convention (`gdt_` for deploy tokens) |
| Manifest code lives 10 minutes, not one hour | spec FR-046 |
| No `/app/hook/…`, `/app/installations/{id}/suspended`, `DELETE /app/installations/{id}`, `/orgs/{org}/installations` | owner and app-owner management is web-only in this release (research D23) |
| Exceeding a token request is `422`, never silently reduced | spec FR-020 |
