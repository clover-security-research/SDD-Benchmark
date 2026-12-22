# Contract: REST API (`/api/v1`)

Paths and fields follow the GitHub Apps API where it exists (docs/guidelines-backend.md "GitHub API compatibility"); Gitea-only endpoints are marked **(Gitea)**. Request/response structs live in `modules/structs/app.go` and are registered in `routers/api/v1/swagger/`. Lists support `page`/`limit` and set `X-Total-Count`. Errors use `#/responses/error`. When `[apps] ENABLED=false` every endpoint below returns 404.

## Structs

```text
App            { id, slug, name, description, owner: User, html_url, external_url, logo_url,
                 permissions: {category: level}, events: [string], public: bool,
                 client_id, created_at, updated_at }
AppInstallation{ id, app_id, app_slug, account: User, repository_selection: "all"|"selected",
                 permissions, events, suspended_at, suspended_by: User?,
                 has_pending_changes: bool, html_url, created_at, updated_at }
InstallationToken { token, expires_at, permissions, repository_selection, repositories?: [Repository] }
AppManifestConversion { App + client_secret, webhook_secret, pem }
CreateInstallationTokenOption { repositories?: [string], repository_ids?: [int64], permissions?: {category: level} }
CreateInstallationOption (Gitea) { app_slug, repository_selection, repository_ids?: [int64] }
EditInstallationOption (Gitea)   { repository_selection?, repository_ids? }
```

## App-identity endpoints (app assertion only)

| Method & path | Result |
|---|---|
| `GET /app` | 200 `App` (the authenticated app) |
| `GET /app/installations` | 200 `[AppInstallation]` of this app only |
| `GET /app/installations/{installation_id}` | 200; 404 if it belongs to another app |
| `POST /app/installations/{installation_id}/access_tokens` | 201 `InstallationToken`; 422 if narrowing exceeds installation (no silent trim, FR-020); 403 if suspended; 404 other app |

## Installation-token endpoints

| Method & path | Result |
|---|---|
| `GET /installation/repositories` | 200 `{total_count, repositories: [Repository]}` reachable by this token |
| `DELETE /installation/token` | 204; token unusable at once |

All existing repository endpoints accept the token subject to its permission (contracts/app-authentication.md). Account-level endpoints (`/user/*`, `/admin/*`, `/notifications`, settings) return 403 through the derived token scope.

## Public / owner endpoints (session, PAT, OAuth2)

| Method & path | Who | Result |
|---|---|---|
| `GET /apps/{app_slug}` | anyone who can see the app (public, or owner) | 200 `App` without client data |
| `GET /user/installations` | signed-in user | installations on accounts the user owns (user + owned orgs) |
| `POST /user/installations` (Gitea) | the user | 201 `AppInstallation` on the user account |
| `GET /orgs/{org}/installations` | org owners | 200 `[AppInstallation]` |
| `POST /orgs/{org}/installations` (Gitea) | org owners | 201; 403 private app of another owner; 409 + `Location` of existing installation |
| `PATCH /user/installations/{id}` / `PATCH /orgs/{org}/installations/{id}` (Gitea) | account owners | 200; changes selection |
| `PUT /user/installations/{id}/repositories/{repository_id}` | account owners | 204 (GitHub path) |
| `DELETE /user/installations/{id}/repositories/{repository_id}` | account owners | 204 (GitHub path) |
| `PUT .../installations/{id}/suspended` | account owners | 204 suspend |
| `DELETE .../installations/{id}/suspended` | account owners | 204 unsuspend |
| `POST .../installations/{id}/accept` (Gitea) | account owners | 200; accept pending permissions/events |
| `DELETE /user/installations/{id}` / `DELETE /orgs/{org}/installations/{id}` | account owners | 204 uninstall |
| `GET /repos/{owner}/{repo}/installations` (Gitea) | repo admins | installations covering the repository |

Token scopes for these routes: `read/write:user` for `/user/installations`, `read/write:organization` for `/orgs/{org}/installations`, `read/write:repository` for the repository route. Installation tokens and user-to-server tokens are refused here (an app cannot manage installations).

## Manifest conversion

| Method & path | Auth | Result |
|---|---|---|
| `POST /app-manifests/{code}/conversions` | none | 201 `AppManifestConversion`; 404 if unknown, used or expired |

## Site administration

| Method & path | Result |
|---|---|
| `GET /admin/apps` | 200 `[App]` with `installations_count` |
| `PUT /admin/apps/{app_slug}/suspended` | 204 instance-wide suspend |
| `DELETE /admin/apps/{app_slug}/suspended` | 204 lift |

## Response additions on existing objects

- `Issue`, `Comment`, `Release`, `PullReview`: `via_app?: {id, slug, name, html_url}` when created with a user-to-server token.
- `User.type` already exposes `bot`; app bot users add `app_slug`.

App registration, editing, keys and deliveries are managed in the web UI only (contracts/web-ui.md), matching GitHub.
