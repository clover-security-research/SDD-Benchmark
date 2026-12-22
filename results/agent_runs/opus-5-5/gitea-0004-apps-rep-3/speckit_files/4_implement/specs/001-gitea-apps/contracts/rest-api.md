# Contract: REST API (`/api/v1`)

These endpoints follow GitHub's App API paths and field names where they exist (`docs/guidelines-backend.md` "GitHub API compatibility"). All request and response bodies are structs in `modules/structs/app.go`, registered in `routers/api/v1/swagger/`. Lists support `page` and `limit` and set `X-Total-Count`.

When `[apps] ENABLED = false`, every endpoint below returns `404`.

## Shared response types

`App`:

```json
{
  "id": 1, "slug": "releasedesk", "name": "ReleaseDesk", "description": "",
  "owner": { "...User": "" }, "html_url": "", "external_url": "", "logo_url": "",
  "client_id": "", "public": true,
  "permissions": { "metadata": "read", "contents": "write" },
  "events": ["push", "release"],
  "bot": { "...User": "" },
  "suspended_at": null, "created_at": "", "updated_at": "",
  "installations_count": 3
}
```

`installations_count` is returned only to the app owner, the app itself and site admins.

`Installation`:

```json
{
  "id": 7, "app_id": 1, "app_slug": "releasedesk",
  "account": { "...User": "" },
  "repository_selection": "all|selected",
  "permissions": { "contents": "write" },
  "pending_permissions": { "issues": "write" },
  "events": ["push"],
  "suspended_at": null, "suspended_by": null,
  "created_at": "", "updated_at": ""
}
```

`permissions` are the effective permissions.

`InstallationToken`:

```json
{
  "token": "gai_…", "expires_at": "",
  "permissions": { "contents": "read" },
  "repository_selection": "all|selected",
  "repositories": [ { "...Repository": "" } ]
}
```

`repositories` is omitted when the selection is `all` and the request didn't narrow it.

`AppKey`:

```json
{ "id": 3, "fingerprint": "SHA256:…", "created_at": "" }
```

On create the response also includes `"private_key": "-----BEGIN RSA PRIVATE KEY-----…"`. It is returned once and never again.

## App endpoints (App JWT only, see [authentication.md](./authentication.md))

| Method & path | Purpose | Success |
|---|---|---|
| `GET /app` | The authenticated app | 200 `App` |
| `GET /app/installations` | The app's own installations only (FR-018) | 200 `[]Installation` |
| `GET /app/installations/{installation_id}` | One of its installations, else 404 | 200 `Installation` |
| `POST /app/installations/{installation_id}/access_tokens` | Issue an installation token | 201 `InstallationToken` |
| `GET /app/hook/config` / `PATCH /app/hook/config` | Webhook URL, content type and active flag (the secret is write-only) | 200 |
| `GET /app/hook/deliveries` | Recent deliveries (`installation_id` included) | 200 `[]HookDelivery` |
| `GET /app/hook/deliveries/{delivery_id}` | Request and response details | 200 `HookDelivery` |
| `POST /app/hook/deliveries/{delivery_id}/attempts` | Redeliver | 202 |

`POST …/access_tokens` takes this body. Every field is optional.

```json
{ "repositories": ["billing-api"], "repository_ids": [42], "permissions": { "contents": "read" } }
```

Response codes:

| Code | When |
|---|---|
| 422 | A repository is outside the selection, there are more than 500 repositories, a permission is above the effective permission, or a category is unknown (FR-020) |
| 403 | The installation or app is suspended |

Each issued token is recorded as an audit event (FR-049).

## Installation-token endpoints (installation token only)

| Method & path | Purpose | Success |
|---|---|---|
| `GET /installation/repositories` | Repositories the current token can reach (FR-025). GitHub shape: `{ "total_count", "repository_selection", "repositories": [] }` | 200 |
| `DELETE /installation/token` | Revoke the calling token (AS-3.9) | 204 |

All existing endpoints (repositories, contents, issues, pulls, releases, statuses, packages, org members) accept installation tokens within their limits.

## Manifest conversion (no authentication)

| Method & path | Purpose | Success |
|---|---|---|
| `POST /app-manifests/{code}/conversions` | Exchange a manifest code once, within 10 minutes | 201 `App` + `client_secret`, `webhook_secret`, `pem` |

An unknown, used or expired code returns 404.

## Public app information

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /apps/{app_slug}` | any or none | A public app, or a private app if the caller owns it; otherwise 404 |

## App management (owner, session or token with `write:user` / `write:organization`)

The same handlers serve `/user/apps` (the authenticated user's own apps) and `/orgs/{org}/apps` (organization owners only).

| Method & path | Purpose | Success |
|---|---|---|
| `GET …/apps` | List owned apps | 200 `[]App` |
| `POST …/apps` | Register an app (`CreateAppOption`). Returns `client_secret` and `webhook_secret` once | 201 `App` |
| `GET …/apps/{app_slug}` | Get an app | 200 `App` |
| `PATCH …/apps/{app_slug}` | Edit any field (`EditAppOption`, all optional). Permission and event changes notify installation owners (FR-043) | 200 `App` |
| `DELETE …/apps/{app_slug}` | Delete an app | 204 |
| `POST …/apps/{app_slug}/client_secret` | Regenerate the client secret, returned once | 201 |
| `POST …/apps/{app_slug}/webhook_secret` | Regenerate the webhook secret, returned once | 201 |
| `GET …/apps/{app_slug}/keys` | List keys | 200 `[]AppKey` |
| `POST …/apps/{app_slug}/keys` | Generate a key; 422 when 2 already exist (AS-1.3) | 201 `AppKey` + `private_key` |
| `DELETE …/apps/{app_slug}/keys/{id}` | Delete a key (immediate) | 204 |

`CreateAppOption` fields:

- `name` (required)
- `description`
- `homepage_url` (required)
- `logo_url`
- `webhook_url`
- `webhook_active` (default true)
- `webhook_secret` (optional; generated when empty)
- `callback_urls` (required, ≥1)
- `public`
- `permissions`
- `events`

Error responses:

| Code | When |
|---|---|
| 422 | The slug is taken, a value is invalid, or a logo download failed. The message carries status, content type and reason, never the body |
| 403 | User apps are disallowed, or the caller isn't an org owner |
| 409 | The per-owner limit is reached |

## Installation management (account owners, session or token)

The same handlers serve `/user/installations` (installations on the user's account) and `/orgs/{org}/installations` (org owners). `/user/installations` keeps GitHub's meaning when called with a user-to-server token: it lists installations of that app the user can access.

| Method & path | Purpose | Success |
|---|---|---|
| `GET …/installations` | List | 200 `[]Installation` |
| `POST …/installations` | Install: `{ "app_slug", "repository_selection", "repository_ids" }`. 422 when the app is private and the account isn't its owner, when the app is suspended, or when it is already installed (the body then returns the existing ID) | 201 `Installation` |
| `GET …/installations/{id}` | Get | 200 |
| `DELETE …/installations/{id}` | Uninstall | 204 |
| `PUT …/installations/{id}/suspended` / `DELETE …/installations/{id}/suspended` | Suspend / unsuspend | 204 |
| `GET …/installations/{id}/repositories` | Selected repositories | 200 |
| `PATCH …/installations/{id}` | `{ "repository_selection", "repository_ids" }` | 200 |
| `PUT …/installations/{id}/repositories/{repo_id}` / `DELETE …` | Add / remove one repository (GitHub path) | 204 |
| `POST …/installations/{id}/permissions/accept` | Accept pending permissions and events | 200 |

Repository side (repo admins):

| Method & path | Purpose |
|---|---|
| `GET /repos/{owner}/{repo}/installations` | Installations covering the repository (FR-015) |
| `POST /repos/{owner}/{repo}/installations/requests` | Request an app `{ "app_slug" }`; notifies owners. 201 |

## Site administration (site admin)

| Method & path | Purpose |
|---|---|
| `GET /admin/apps` | All apps with owner, visibility, install count and suspension (FR-047) |
| `PUT /admin/apps/{app_slug}/suspended` / `DELETE /admin/apps/{app_slug}/suspended` | Instance-wide suspend / unsuspend |

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `POST /repos/{o}/{r}/statuses/{sha}` | Guard becomes `reqCommitStatusWriter()`: code write **or** app `statuses: write` (research R5) |
| `POST /users/{username}/tokens`, admin bot token creation | Refused for app bot accounts (FR-003) |
| Branch protection create/edit (`/repos/{o}/{r}/branch_protections`) | `push_whitelist_usernames`, `merge_whitelist_usernames` and `bypass_allowlist_usernames` accept `<slug>[bot]` when that app's active installation covers the repository (FR-045) |
| Issue, comment, release and review responses | New optional field `via_app` (`{ "id", "slug", "name" }`) when created with a user-to-server token. Additive, no collision with GitHub fields (GitHub uses `performed_via_github_app`, which is also emitted with the same value for compatibility) |
