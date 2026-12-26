# Contract: REST API

All paths are below `/api/v1`. The PRD's endpoint list was not available; reconcile with its section 11 (**PRD-check**). Errors use the standard `#/responses/error` body. Lists accept `page` and `limit` and set `X-Total-Count`.

## Authentication

| Credential | Sent as | Accepted on |
|---|---|---|
| App JWT | `Authorization: Bearer <jwt>` | only the routes under "App JWT" |
| Installation token `gti_...` | `Bearer` or `token`, or Basic with the token as password (any username, for example `x-access-token`) | annotated routes, Git HTTP, LFS, packages |
| User token | as OAuth2 access tokens today | annotated routes, Git HTTP, LFS, packages |

JWT header: `alg: RS256`, `kid: <key id>`. Claims: `iss` (App ID or client ID), `iat`, `exp`; `exp - iat` at most 600 seconds.

## App JWT

| Method and path | Result |
|---|---|
| `GET /app` | 200 `App` |
| `GET /app/installations` | 200 list of `AppInstallation` |
| `GET /app/installations/{id}` | 200 `AppInstallation` |
| `POST /app/installations/{id}/access_tokens` | 201 `AppInstallationToken` |
| `GET /orgs/{org}/installation`, `GET /users/{username}/installation`, `GET /repos/{owner}/{repo}/installation` | 200 `AppInstallation` |

Another app's installation gives the same 404 as one that does not exist.

Token request, all fields optional:

```json
{"repositories": ["billing-api"], "repository_ids": [12], "permissions": {"contents": "read"}}
```

- Omitted fields mean the full installation. An empty repository list is 422, not "all".
- More than 500 repositories, an uncovered or unknown repository (same message), an unknown permission, or more than the installation allows: 422. Nothing is reduced silently.
- Suspended installation: 403.

```json
{
  "token": "gti_...",
  "expires_at": "2027-01-01T13:00:00Z",
  "permissions": {"metadata": "read", "contents": "read"},
  "repository_selection": "selected",
  "repositories": []
}
```

`repositories` is filled only when the request narrowed them.

## Installation token

| Method and path | Result |
|---|---|
| `GET /installation/repositories` | 200 covered repositories |
| `DELETE /installation/token` | 204; the token stops working |

## User token

| Method and path | Result |
|---|---|
| `GET /user` | 200, public profile fields only |
| `GET /user/installations` | 200 active installations the user can reach at least one repository of |
| `GET /user/installations/{id}/repositories` | 200 repositories covered and readable by the user |

## Managing installations

Personal access tokens or Basic authentication; `organization` or `user` scope, read or write; not available to public-only or app tokens. Only the account's owners, not site administrators as such.

`{base}` is `/orgs/{org}/installations` or `/users/{username}/installations` (own account only).

| Method and path | Body | Result |
|---|---|---|
| `GET {base}`, `GET {base}/{id}` | | 200 |
| `POST {base}` | `app_slug`, `consent_revision`, `repository_selection`, `repository_ids` | 201 |
| `PATCH {base}/{id}` | `repository_selection` | 200 |
| `PUT` or `DELETE {base}/{id}/repositories/{repo_id}` | | 204 |
| `PUT` or `DELETE {base}/{id}/suspended` | | 204 |
| `POST {base}/{id}/approve` | `consent_revision` | 200 |
| `DELETE {base}/{id}` | | 204 |

A stale `consent_revision`, or an app already installed: 409. A private app that cannot be installed: 404.

## Apps and manifests

| Method and path | Access | Result |
|---|---|---|
| `GET /apps/{slug}` | signed in, visibility as FR-019 | 200 `App` |
| `POST /app-manifests/{code}/conversions` | none; the code is the credential | 201, once; otherwise 404 |

Conversion response: `App` plus `client_id`, `client_secret`, `webhook_secret`, `key_id`, `pem`.

Site administrators: `GET /admin/apps`, `PUT` and `DELETE /admin/apps/{slug}/suspended`.

## Objects

- `App`: `id`, `slug`, `name`, `owner`, `description`, `html_url`, `external_url`, `permissions`, `events`, `consent_revision`, `created_at`, `updated_at`. `installations_count` only for the app itself, its owner and site administrators.
- `AppInstallation`: `id`, `app_id`, `app_slug`, `account`, `repository_selection`, `permissions`, `events`, `pending_permissions`, `pending_events`, `consent_revision`, `suspended_at`, `created_at`, `updated_at`.
- `performed_via_app` (`id`, `slug`, `name`, or null): added to issues, pull requests, comments, reviews, releases and commits. After the app is deleted, `id` is 0 and the names come from the bot account.

## What app tokens may do

Everything not listed is 403. A repository that is not covered is 404.

| Category | Read | Write adds |
|---|---|---|
| metadata | repository, topics, languages and licenses list, `/repos/search`, `/user/repos`, `/repositories/{id}` | |
| contents | branches, tags, commits, compare, contents, raw, media, archives, Git objects, code search, issue templates; `POST /file-contents` | files, `diffpatch`, branches, tags |
| issues | issues, comments, labels, milestones, reactions, attachments, timeline, dependencies; search with `type=issues` | create and edit those |
| pull_requests | the same for pull requests, plus reviews, requested reviewers; search with `type=pulls`; with contents read also diff, files, commits | create, edit, review; with contents write also update and merge |
| statuses | commit statuses | create statuses |
| releases | releases and assets | create, edit, delete releases and assets |
| packages | list, read, download | publish, delete, link |
| members | organization members, on the installation's account only | |

`/version`, `/markup`, `/markdown`, `/gitignore`, `/licenses`, `/label/templates` and `/settings/*` are open to app tokens as public instance information.

Always refused, among others: repository creation, settings, transfer and deletion; collaborators, teams, hooks, deploy keys, branch and tag protection; Actions (runs, secrets, variables, runners); wiki; projects; user settings, keys, emails, tokens; notifications, stars, watches, time tracking; activity feeds; managing apps and installations; administration.
