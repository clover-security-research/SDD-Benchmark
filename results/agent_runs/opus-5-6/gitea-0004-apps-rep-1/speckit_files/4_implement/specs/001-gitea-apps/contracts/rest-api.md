# Contract: REST API

Base path `/api/v1`. Paths and fields follow [GitHub's Apps API](https://docs.github.com/en/rest/apps/apps) where the feature matches. Lists use `page` and `limit` and set `X-Total-Count`. Request and response types go in `modules/structs/app.go` and are registered for Swagger. With the feature off, all endpoints return 404 and app credentials 401.

## Authenticated by app assertion

`Authorization: Bearer <JWT>`: RS256; `iss` = App ID or client ID; `iat` and `exp` required, at most 10 minutes ahead, 60 s skew. No other credential is accepted here, and assertions are accepted nowhere else. Every failure is the same 401.

| Method and path | Result |
|---|---|
| GET `/app` | The app |
| GET `/app/installations` | Its installations |
| GET `/app/installations/{id}` | One installation; 404 if missing or another app's |
| POST `/app/installations/{id}/access_tokens` | 201 with a token |

**Token request** (all optional): `repositories` (names) or `repository_ids`, at most 500; `permissions`.

**Token response**: `token`, `expires_at`, `permissions`, `repository_selection`, and `repositories` if narrowed.

| Status | When |
|---|---|
| 403 | Installation or app suspended |
| 404 | Installation missing or another app's |
| 422 | Request exceeds the installation; the message is the same for an uncovered and a nonexistent repository |

## Authenticated by installation token

Accepted as `Authorization: Bearer`, `Authorization: token`, or as a Basic password (with any user name) or Basic user name, like personal tokens. Never in the query string.

| Method and path | Result |
|---|---|
| GET `/installation/repositories` | Repositories the token reaches |
| DELETE `/installation/token` | 204; token revoked |

## Authenticated by user-to-server token

| Method and path | Result |
|---|---|
| GET `/user` | `id`, `login`, `full_name`, `avatar_url`, `html_url` only |
| GET `/user/installations` | Active installations of the app with a repository the user can access |
| GET `/user/installations/{id}/repositories` | Covered repositories the user can access |

`/login/oauth/authorize`, `/access_token`, `/userinfo` and `/introspect` keep their formats. For apps, scopes other than `openid` and `profile` are ignored, `userinfo` omits email and groups, and refresh tokens are single-use.

## Manifest exchange

POST `/app-manifests/{code}/conversions`, no credential: 201 with the app plus `client_id`, `client_secret`, `webhook_secret` and `pem`. Unknown, used or expired codes return 404. 422 if the app already has two keys; the code stays valid.

## Managed by owners

Ordinary user credentials with `user` or `organization` token scope; never app tokens. `{base}` is `/user` or `/orgs/{org}`. The caller must be that user or a current organization owner; site administrators have no bypass.

| Method and path | Purpose |
|---|---|
| GET, POST `{base}/apps` | List; register, returning `client_id`, `client_secret` and `webhook_secret` once |
| GET, PATCH, DELETE `{base}/apps/{id}` | Show, edit (including `logo_url`), delete |
| GET, POST `{base}/apps/{id}/keys` | List; generate, returning `pem` once. 422 with two keys |
| DELETE `{base}/apps/{id}/keys/{key_id}` | Delete |
| POST `{base}/apps/{id}/client_secret`, `/webhook_secret` | Regenerate, returned once |
| GET `{base}/apps/{id}/deliveries`, `/deliveries/{uuid}` | Recent deliveries |
| POST `{base}/apps/{id}/deliveries/{uuid}/redeliver` | 202; 422 if no longer permitted |
| GET, POST `{base}/app-installations` | List; install with `app_slug`, `revision`, `repository_selection`, `repository_ids` |
| GET, PATCH, DELETE `{base}/app-installations/{id}` | Show, change repositories, uninstall |
| PUT, DELETE `{base}/app-installations/{id}/suspended` | Suspend, unsuspend |
| POST `{base}/app-installations/{id}/review` | `action`: `approve` or `decline`, and `revision` |
| GET `{base}/app-requests`, DELETE `{base}/app-requests/{id}` | List, dismiss |

Installing or approving with an outdated `revision` returns 409 with the current app. Installing twice returns 409 with the existing installation ID. A private app of another owner returns 404.

## Others

| Method and path | Caller | Purpose |
|---|---|---|
| GET `/apps/{slug}` | Anyone who may browse | Public app; 404 for private apps unless owned or installed by the caller |
| GET `/repos/{owner}/{repo}/app-installations` | Repository admin | Installations covering it |
| POST `/repos/{owner}/{repo}/app-requests` | Repository admin | Request `app_slug`, public or owned by the same account; 201, or 200 if already open |
| GET `/admin/apps` | Site administrator | All apps with owner and installation count |
| PUT, DELETE `/admin/apps/{id}/suspended` | Site administrator | Instance-wide suspension |

## Objects

**App**: `id`, `slug`, `name`, `description`, `owner`, `html_url`, `external_url`, `client_id`, `public`, `permissions`, `events`, `revision`, `suspended_at`, `created_at`, `updated_at`; `installations_count` for the owner and site administrators only.

**Installation**: `id`, `app_id`, `app_slug`, `account`, `repository_selection`, `permissions`, `events`, `suspended_at`, `created_at`, `updated_at`; `pending` (`revision`, `permissions`, `events`, `declined`) for account owners only.

**Added to existing objects**: `performed_via_app` (`id`, `slug`, `name`, `html_url`) on issues, comments, reviews, releases and commits, read-only.

## Client libraries

Tried against a local instance, with `http://<host>/api/v1` as base address:

| Library | Result |
|---|---|
| Go: `ghinstallation` 2.19.0 with `go-github` 75 | Assertion, installations, tokens with options, repositories and revoking work |
| JavaScript: `octokit` 5.0.7 with `@octokit/auth-app` 8.3.1 | App and installation authentication, iterating installations and repositories, creating issues, reading contents work |

Known differences:

- `target_type`, `access_tokens_url` and similar fields of GitHub's installation object are missing. `account.type` has the type.
- `go-github` creates an issue but fails to decode the answer, because `repository.owner` in Gitea's issues is a string. This concerns all Gitea tokens, not only apps.
- `go-github` appends `/api/v3/` to enterprise addresses, so `BaseURL.Path` has to be set to `/api/v1/`.
