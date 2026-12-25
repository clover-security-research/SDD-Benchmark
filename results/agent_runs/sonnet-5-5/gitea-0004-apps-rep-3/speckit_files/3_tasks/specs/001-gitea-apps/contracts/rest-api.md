# Contract: REST API

Base path `/api/v1`. Errors use the existing API error shape. Auth column: **JWT** = app assertion (`Authorization: Bearer <jwt>`), **IT** = installation token, **UT** = user token, **Session/PAT** = ordinary user auth.

## App identity (JWT)
| Method & path | Purpose | Notes |
|---|---|---|
| `GET /app` | Current app | FR-011 |
| `GET /app/installations` | List installations, paginated | |
| `GET /app/installations/{id}` | One installation | |
| `POST /app/installations/{id}/access_tokens` | Issue installation token | Body `{repositories?: [name], repository_ids?: [id], permissions?: {category: level}}`. 201 `{token, expires_at, permissions, repository_selection}`. 422 if asks for more than allowed. 403 if suspended or app suspended. |
| `DELETE /app/installations/{id}` | Uninstall by the app | |

JWT rules: RS256, `kid` fingerprint, `iss` App ID, `exp-iat ≤ 600 s`, 60 s leeway, key must belong to `iss`. All failures return 401 with the same body.

## Installation token (IT)
| Method & path | Purpose |
|---|---|
| `GET /installation/repositories` | Repositories in scope, paginated |
| `DELETE /installation/token` | Revoke current token |
| any repository, issue, PR, release, status, package, org-members read endpoint | Limited by repository and permission |

IT cannot call: `/admin/*`, `/user/*` settings, token, app and installation management endpoints.

## User token (UT)
Obtained through `/login/oauth/authorize` and `/login/oauth/access_token` (existing endpoints, app `client_id`). Refresh with `grant_type=refresh_token`. Access = min(user, installation) on covered repositories.

## Management (Session/PAT)
| Method & path | Purpose |
|---|---|
| `GET/POST /user/apps`, `GET/PATCH/DELETE /user/apps/{slug}` | Apps owned by user |
| `GET/POST /orgs/{org}/apps`, `GET/PATCH/DELETE /orgs/{org}/apps/{slug}` | Org apps (owners) |
| `GET/POST /user/apps/{slug}/keys`, `DELETE .../keys/{id}` | POST returns `private_key` once; 422 on third key |
| `POST /user/apps/{slug}/client_secret` | Regenerate secret |
| `GET /user/apps/{slug}/deliveries`, `POST .../deliveries/{id}/redelivery` | Recent deliveries |
| `GET /orgs/{org}/installations`, `GET /user/installations` | Installations on an account |
| `PATCH /orgs/{org}/installations/{id}` | Change selection, suspend/unsuspend, approve updates |
| `DELETE /orgs/{org}/installations/{id}` | Uninstall |
| `GET /user/apps/authorized`, `DELETE /user/apps/authorized/{id}` | Review and revoke |
| `GET /apps` | Public directory |
| `GET /admin/apps`, `POST /admin/apps/{id}/suspend`, `POST /admin/apps/{id}/unsuspend` | Site admin |
| `POST /app-manifests/{code}/conversions` | Unauthenticated one-shot exchange. 201 `{id, slug, client_id, client_secret, webhook_secret, pem}`; 404 when used or expired |

## Webhook delivery to apps
Payload = existing repository webhook payload plus `installation: {id, account: {id, login}}`. Headers follow repository webhooks, signed with the app webhook secret. Lifecycle events: `installation` (`created|deleted|suspend|unsuspend`) and `installation_repositories` (`added|removed`).

Swagger annotations are required on every endpoint; run `make generate-swagger`.
