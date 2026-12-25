# Contract: REST API for apps and installations

**Feature**: `001-gitea-apps` | Covers FR-002 to FR-010, FR-013, FR-027, FR-028, FR-029

Paths follow the GitHub Apps API so that existing GitHub client code works (`docs/guidelines-backend.md`,
GitHub API compatibility). Swagger comments and the `modules/structs` types are generated from
the routes (`make generate-swagger`).

## Authentication per route group

| Group | Credential | Who |
| :--- | :--- | :--- |
| `/api/v1/app/...` | App JWT (RS256, signed with an app key, at most 10 minutes) | The app itself |
| `/api/v1/app/installations/{id}/access_tokens` | App JWT only | The app |
| `/api/v1/installation/...` | Installation credential | The app, for one installation |
| `/api/v1/user/apps/...`, `/api/v1/orgs/{org}/installations/...` | Session, or a normal access token | Owners and users |
| `/api/v1/repos/...` | Installation credential, OAuth2 user token, or other existing methods | Anything acting on a repo |

No other credential is accepted on the app routes (FR-004).

## App routes (app JWT)

| Method | Path | Success | Notes |
| :--- | :--- | :--- | :--- |
| GET | `/api/v1/app` | 200 | The authenticated app. |
| GET | `/api/v1/app/installations` | 200 | Installations of this app. Paginated, sets `X-Total-Count`. |
| GET | `/api/v1/app/installations/{id}` | 200 | One installation. |
| POST | `/api/v1/app/installations/{id}/access_tokens` | 201 | Issues an installation credential. Body optional: `repositories` (subset of selection) and `permissions` (subset of the computed set). Refused with 422 when a requested item is outside the limit (FR-006). Response includes `token`, `expires_at`, `permissions`, `repository_selection`. |

## Installation credential routes

| Method | Path | Success | Notes |
| :--- | :--- | :--- | :--- |
| DELETE | `/api/v1/installation/token` | 204 | Revokes the presented credential immediately (FR-010). |
| GET | `/api/v1/installation/repositories` | 200 | Repositories covered by the credential. |

## Owner routes (session or access token with owner rights)

| Method | Path | Success | Notes |
| :--- | :--- | :--- | :--- |
| GET | `/api/v1/orgs/{org}/installations` | 200 | Lists installations on the account. |
| PUT | `/api/v1/orgs/{org}/installations/{id}/repositories/{repo}` | 204 | Adds a repository to a selected-repositories installation. Owners only (FR-027). |
| DELETE | `/api/v1/orgs/{org}/installations/{id}/repositories/{repo}` | 204 | Removes it; access stops at once (edge case). |
| PUT | `/api/v1/orgs/{org}/installations/{id}/suspended` | 204 | Owner suspension (FR-009). |
| DELETE | `/api/v1/orgs/{org}/installations/{id}/suspended` | 204 | Lifts an owner suspension. Refused while suspended instance-wide (US10). |
| DELETE | `/api/v1/orgs/{org}/installations/{id}` | 204 | Uninstalls (FR-009). |

The user-level variants use `/api/v1/user/installations/...` with the same bodies.

## Error responses

Standard Gitea error shape via `#/responses/error`. Status codes:

- 401: missing or invalid credential, expired, revoked, deleted key, suspended installation.
- 403: credential is valid but the request is outside its installation or permissions.
- 404: unknown installation, or a repository that is not visible to the caller.
- 422: a request for permissions or repositories beyond the computed limit (FR-006).

A suspended installation's credentials return 401 with a message that says the installation
is suspended, so the app can tell it apart from an expired token.

## Stability

- New fields may be added to responses. Existing fields are not removed (`docs/guidelines-backend.md`).
- The token is returned only in the creation response.
