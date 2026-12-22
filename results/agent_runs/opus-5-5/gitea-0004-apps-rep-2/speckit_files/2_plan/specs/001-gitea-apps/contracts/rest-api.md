# Contract: REST API (v1) for Gitea Apps

Base path `/api/v1`. Paths, fields and status codes follow the GitHub Apps REST API where possible (docs/guidelines-backend.md). Request/response structs live in `modules/structs/app.go` and are registered in `routers/api/v1/swagger`. Lists support `page`/`limit` and set `X-Total-Count`. Errors use the standard `#/responses/error` shape. All routes return 404 when `[apps] ENABLED = false`.

## Credentials

### App assertion (JWT)

Sent as `Authorization: Bearer <jwt>`. Accepted **only** on routes marked *App assertion*; every other credential is rejected there with 401, and the assertion is rejected everywhere else with 401.

```text
Header:  {"alg": "RS256", "typ": "JWT", "kid": "SHA256:<base64 fingerprint of an active key of the issuer app>"}
Claims:  {"iss": "<app id>", "iat": <unix>, "exp": <unix>}
```

Rejected when: `alg` ≠ RS256; `kid` missing or not a key of app `iss`; signature invalid; `exp − iat > 600`; `iat > now + 60`; `exp < now − 60`; app missing or suspended instance-wide; feature disabled.

### Installation token

Opaque `gtis_` + 40 hex characters. Sent as `Authorization: Bearer <token>` / `token <token>` on the API, or as the password of HTTP Basic auth (any username, conventionally `x-access-token`) for Git HTTP, LFS and package registries. Acts as `<slug>[bot]`.

### User-to-server token

OAuth2 access token (JWT) obtained via `/login/oauth/authorize` + `/login/oauth/access_token` with the app's client ID/secret. `expires_in` = `USER_TOKEN_LIFETIME` seconds (default 28800); refresh token valid `[oauth2] REFRESH_TOKEN_EXPIRATION_TIME`. Acts as the user, limited per research R6.

### Forbidden for app credentials

Installation and user-to-server tokens get 403 on: PAT endpoints (`/users/{username}/tokens`), deploy-key and deploy-token management (`/repos/{owner}/{repo}/keys/**`), `/user/keys`, `/user/gpg_keys`, `/user/applications/oauth2`, `/user/settings`, `/user/emails`, `/admin/**`, `/app/**`, and any endpoint requiring a token scope category not granted (`admin`, `user`, `notification`, `activitypub`, `write:organization`). App assertions get 401 on every route outside `/app/**`.

## Endpoints

### App identity — *App assertion*

| Method & path | Response | Notes |
|---|---|---|
| `GET /app` | 200 `App` | the authenticated app |
| `GET /app/installations` | 200 `[]Installation` | paginated, includes suspended (with `suspended_at`) |
| `GET /app/installations/{installation_id}` | 200 `Installation` | 404 if not this app's |
| `POST /app/installations/{installation_id}/access_tokens` | 201 `InstallationToken` | body `CreateInstallationTokenOption`; 403 if installation or app suspended; 422 if narrowing exceeds grants |

`CreateInstallationTokenOption` (all optional):

```json
{ "repositories": ["billing-api"], "repository_ids": [42], "permissions": {"issues": "read"} }
```

`InstallationToken`:

```json
{ "token": "gtis_…", "expires_at": "2026-12-12T13:00:00Z",
  "permissions": {"metadata": "read", "issues": "read"},
  "repository_selection": "selected",
  "repositories": [ /* Repository, only when narrowed or selection = selected */ ] }
```

### Installation token self-service — *Installation token*

| Method & path | Response | Notes |
|---|---|---|
| `GET /installation/repositories` | 200 `{"total_count": n, "repositories": [Repository]}` | repositories the current token can access (FR-019) |
| `DELETE /installation/token` | 204 | revokes the presented token |

All existing repository endpoints (`/repos/{owner}/{repo}/**`) accept installation tokens subject to coverage and permissions; inaccessible repositories return 404.

### User-to-server — *User-to-server token*

| Method & path | Response | Notes |
|---|---|---|
| `GET /user/installations` | 200 `{"total_count", "installations": [Installation]}` | active installations of the token's app on accounts where the user can read at least one covered repository |
| `GET /user/installations/{installation_id}/repositories` | 200 `{"total_count", "repositories": [Repository]}` | covered ∩ readable by user |

### Public app info — any credential or anonymous (subject to `REQUIRE_SIGNIN_VIEW`)

| Method & path | Response | Notes |
|---|---|---|
| `GET /apps/{app_slug}` | 200 `App` | 404 for private apps unless caller owns them; `installations_count` only for owners/site admins |

### Manifest conversion — unauthenticated

| Method & path | Response | Notes |
|---|---|---|
| `POST /app-manifests/{code}/conversions` | 201 `AppFromManifest` | single use, 10 min; 404 otherwise |

`AppFromManifest` = `App` + `{"client_id", "client_secret", "webhook_secret", "pem"}`.

## Structs

`App`:

```json
{ "id": 7, "slug": "releasedesk", "name": "ReleaseDesk",
  "owner": { /* User */ }, "description": "", "external_url": "https://…",
  "html_url": "https://gitea.example/-/apps/releasedesk", "logo_url": "https://gitea.example/avatars/…",
  "client_id": "…", "public": true,
  "permissions": {"metadata": "read", "contents": "write"},
  "events": ["push", "release"],
  "bot": { /* User of <slug>[bot] */ },
  "installations_count": 3,
  "suspended_at": null,
  "created_at": "…", "updated_at": "…" }
```

`Installation`:

```json
{ "id": 11, "app_id": 7, "app_slug": "releasedesk",
  "account": { /* User or Organization */ },
  "repository_selection": "all" | "selected",
  "permissions": { /* accepted ∩ current */ }, "events": [ … ],
  "pending_permissions": { /* app permissions not yet accepted, omitted if none */ },
  "suspended_at": null, "suspended_by": null,
  "html_url": "…", "created_at": "…", "updated_at": "…" }
```

Content structs `Issue`, `Comment`, `PullReview`, `Release` gain `"performed_via_app": App | null` (FR-024).

## Status code summary

| Situation | Code |
|---|---|
| Missing/invalid/expired credential, wrong credential type on `/app/**` | 401 |
| App credential on forbidden endpoint, suspended installation/app at token issue | 403 |
| Resource not visible to credential (incl. uncovered repository) | 404 |
| Narrowing exceeds grants, invalid permission name/level | 422 |
