# Gitea Apps interface contracts

## REST v1

All paths below are relative to `/api/v1`. Use JSON, standard v1 errors and `page`, `limit` and `X-Total-Count` for lists. The owner credential must be an authenticated Gitea user with the appropriate management scope and current account authority. Use `401` for missing or invalid credentials, `403` for denied operations, `404` where an object is outside the caller's visibility, `409` for conflicts or stale review, and `422` for invalid input.

| Caller | Method and path | Contract |
| --- | --- | --- |
| Public | GET `/apps`, `/apps/{slug}` | Public registration metadata. An authorized owner can inspect their private registration. No credentials or install counts. |
| Registration owner | GET, POST `/user/apps` or `/orgs/{org}/apps` | List owned apps or create one (201). Creation returns app ID, slug, bot identity and client credentials. |
| Registration owner | PATCH, DELETE `/apps/{slug}` | Update supplied fields (200), or retire the app (204). Updates return the requested grant revision. |
| Registration owner | GET, POST `/apps/{slug}/keys`; DELETE `/apps/{slug}/keys/{fingerprint}` | List fingerprints and timestamps, create a key and return its private PEM once (201), or remove a key (204). |
| Account owner | GET, POST `/user/app-installations` or `/orgs/{org}/app-installations` | List installations or create one (201), accepting app ID, reviewed revision and repository selection. |
| Account owner | GET, PATCH, DELETE on either installation collection's `/{id}` | Inspect current and pending grants, edit selection/state or approve a specific requested revision (200), or uninstall (204). |
| Site administrator | GET `/admin/apps`; PATCH `/admin/apps/{id}` | List registrations with installation counts and suspend or resume an app. |
| App assertion | GET `/app`, `/app/installations`, `/app/installations/{id}` | Inspect the assertion's app and its own installations. |
| App assertion | POST `/app/installations/{id}/access_tokens` | Issue a scoped token (201). Optional `repository_ids` specifies the requested subset, and optional `permissions` specifies requested levels. An omitted field uses the approved scope for that dimension. Return `token`, `expires_at`, effective `permissions` and issued repository IDs. |
| Installation token | GET `/installation/repositories`; DELETE `/installation/token` | List currently eligible repositories from the token snapshot, or revoke the presented token (204). |
| Conversion code holder | POST `/app-manifests/{code}/conversions` | Return app ID, client credentials, webhook secret and private PEM once (201). Invalid, expired or consumed codes return a generic 404. Redact this route's code from access logs. |
| Authorized repository actor | POST `/repos/{owner}/{repo}/check-runs`; PATCH `/repos/{owner}/{repo}/check-runs/{id}` | App with checks write creates a run for a SHA, or updates its own run's state/conclusion. Use the existing commit status endpoint for statuses. |

Registration and manifest settings cover identity, homepage, description, logo URL, visibility, webhook settings, callbacks, permissions and events. Updates accept optional fields. Permissions are keyed by `metadata`, `contents`, `issues`, `pull_requests`, `checks`, `releases`, `packages` and `members` with `none`, `read` or `write` where supported. `checks` covers commit statuses and check runs. `members` is restricted to read and the installation's own organization. Metadata is read within covered scope. Selection is `all` or `selected` with stable repository IDs. Secret-bearing responses use `Cache-Control: no-store`.

## Credentials and operations

- App assertions use Bearer JWTs, pinned to RS256, with `kid` equal to the lowercase hex SHA-256 public-key fingerprint and `iss` equal to the app ID as a decimal string. `iat` and `exp` are NumericDate values and `0 < exp - iat ≤ 600` seconds. Allow up to 60 seconds of verifier clock skew. Only the app routes that require assertions accept this credential.
- Installation tokens use Bearer on REST and the bot username with the token as password for Git HTTP and LFS. Registry auth carries the token via each supported protocol's credential flow, preserving scope through any exchange. Current app/installation state and repository coverage are always required. Issued grants expire within one hour.
- Delegated tokens are issued through the existing OAuth2 authorization-code and token endpoints, with explicit consent and registered callback matching. Support refresh and revocation, default to eight-hour access and 30-day refresh, and scope resource access to the intersection of current user privileges and approved installation grants. Repository listings filter using that same intersection. Attribute API-created commits, issues, comments, releases and reviews to the user with the app shown as origin.
- Map contents to Git/LFS and source operations, releases to release operations, issues/pull requests to their respective resources, checks to statuses and runs, packages to currently linked repositories, and members to the installed organization. Require both grants for operations that act on multiple resources or permission categories. Branch protection allowlists are evaluated after app authorization. Filter and authorize each resolved target within a batch or listing.

## Web and webhook behavior

- Personal and organization settings expose registration, keys, installation review, pending changes and delivery history. The public directory exposes public apps. Repository settings show covered installations and let repository admins request an eligible app. Admin settings expose instance-wide app lifecycle controls.
- Installation confirmation returns `installation_id` to the configured setup callback. Manifest preview accepts a signed-in owner's submitted JSON form and returns a session-bound review. Confirmation requires owner authority and CSRF protection and redirects to the reviewed conversion URL with `code` and any supplied client `state`. Errors identify affected fields and safely echo values. Logo fetch errors may show status and content type.
- Ordinary webhooks preserve existing event fields and add `installation: {id, account}`. Sign the exact body with the existing hex HMAC-SHA256 `X-Gitea-Signature` header. Keep existing delivery identifiers and event headers. Lifecycle events carry installation/account identifiers, transition action and affected repository IDs as applicable. Redelivery uses the same dispatch eligibility boundary as the initial attempt. Lifecycle notices for committed transitions can dispatch after the installation stops if the destination remains enabled.
