# Contract: App-level and installation-token API

Base path `/api/v1`. Naming follows GitHub's REST API (guidelines-backend: GitHub API compatibility). All endpoints return 404 when apps are disabled. Lists support `page`/`limit` and set `X-Total-Count`.

## Authentication

| Credential | Header | Accepted by |
|------------|--------|-------------|
| App JWT (RS256, `iss` = App ID, `exp − iat ≤ 600 s`, 60 s skew) | `Authorization: Bearer <jwt>` | `/app/*` only |
| Installation token (`gia_…`) | `Authorization: Bearer` or `token` | repository, issue, PR, release, status, package, org-member API; Git over HTTP (basic auth password); LFS; package registries |
| User token (OAuth2, app-linked) | `Authorization: Bearer` | same surface, capped by the user |

Rejected with 401: wrong algorithm, key not belonging to the named app, deleted key, expired or over-long JWT, `iat` more than 60 s ahead, suspended or disabled app.

## Endpoints (JWT)

| Method | Path | Result |
|--------|------|--------|
| GET | `/app` | 200 `App` (id, slug, name, owner, permissions, events, html_url) |
| GET | `/app/installations` | 200 `[Installation]` (only this app's) |
| GET | `/app/installations/{id}` | 200 `Installation`; 404 for another app's |
| POST | `/app/installations/{id}/access_tokens` | 201 `InstallationToken` |

### POST access_tokens

Request (all optional): `{"repositories": ["owner/name"] | "repository_ids": [int], "permissions": {"issues": "read"}}`.

Response: `{"token": "gia_…", "expires_at": "RFC3339", "permissions": {...}, "repository_selection": "all|selected", "repositories": [...]}`; token shown only here.

Errors: 403 installation suspended or app suspended; 422 repositories outside the selection or permissions above the effective set (never silently widened); 404 unknown installation.

## Endpoints (installation token)

| Method | Path | Result |
|--------|------|--------|
| GET | `/installation/repositories` | 200 repositories the token can access (FR-020) |
| DELETE | `/installation/token` | 204 revokes the presented token at once |

Denied with 403 for installation tokens: user settings, site administration, app and token management, repository deletion, issuing tokens, any route outside its permission categories.

## Permission category → access

| Category | Reaches |
|----------|---------|
| metadata (read) | repository info, listings of covered repositories |
| contents | code, branches, tags, git data, Git over HTTP and LFS |
| issues | issues, comments, labels, milestones |
| pull_requests | pull requests, reviews, merges |
| commit_statuses | commit status create/read |
| releases | releases and assets |
| packages | package registries and API |
| members (read) | organization member list |

## Shared structs

`App`, `Installation` (`id`, `app_id`, `account`, `repository_selection`, `permissions`, `events`, `suspended_at`, `suspended_by`, `created_at`, `updated`), `InstallationToken`. Defined in `modules/structs/app.go` and registered under `routers/api/v1/swagger/`.
