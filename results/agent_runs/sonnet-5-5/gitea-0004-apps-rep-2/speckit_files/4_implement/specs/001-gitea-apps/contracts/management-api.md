# Contract: Management API

Same permission rules as the web UI (FR-040). Auth: normal user token (scope `write:user`/`write:organization`/`write:admin` as listed); installation tokens are denied. Swagger comments and structs follow `docs/guidelines-backend.md`.

## Apps (owner = user or organization owner)

| Method | Path | Notes |
|--------|------|-------|
| GET/POST | `/user/apps`, `/orgs/{org}/apps` | list and create (POST 201); create returns app, client id; client secret shown once |
| GET/PATCH/DELETE | `/apps/{slug}` | read public apps or own apps, edit, delete (204) |
| GET/POST | `/apps/{slug}/keys` | POST returns the private key PEM once (201) |
| DELETE | `/apps/{slug}/keys/{id}` | 204, immediate |
| GET | `/apps/{slug}/deliveries` | recent deliveries |
| POST | `/apps/{slug}/deliveries/{id}/redeliver` | 204; 422 when installation is suspended or removed |

## Installations

| Method | Path | Notes |
|--------|------|-------|
| GET | `/user/installations`, `/orgs/{org}/installations` | account owners only |
| POST | `/apps/{slug}/installations` | body: `account`, `repository_selection`, `repositories`, `permissions_hash`; 201; 409 when hash differs from current app permissions |
| PUT/DELETE | `/user/installations/{id}/repositories/{repo_id}` and org equivalent | add/remove selected repo, 204 |
| PUT/DELETE | `/user/installations/{id}/suspended` and org equivalent | suspend/unsuspend, 204 |
| POST | `/user/installations/{id}/approve` and org equivalent | approve widened permissions/events, 200 |
| DELETE | `/user/installations/{id}` and org equivalent | uninstall, 204 |
| GET | `/repos/{owner}/{repo}/installations` | repo admins |
| POST | `/repos/{owner}/{repo}/app_requests` | repo admin asks owners for an app, 204 |

## Site administration (`write:admin`)

| Method | Path | Notes |
|--------|------|-------|
| GET | `/admin/apps` | all apps with owner, visibility, installation count, suspension |
| PUT/DELETE | `/admin/apps/{slug}/suspended` | suspend/unsuspend instance-wide, 204 |

Errors: 403 not owner/admin, 404 hidden private app, 422 validation (limits, slug collisions, unknown permission/event).
