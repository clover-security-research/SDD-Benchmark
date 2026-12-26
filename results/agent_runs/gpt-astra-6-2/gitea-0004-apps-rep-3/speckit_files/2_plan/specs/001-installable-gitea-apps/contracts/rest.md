# REST and credential contracts

All paths in the tables are relative to `/api/v1`. Use Gitea's JSON errors, UTC RFC 3339 timestamps, integer database IDs and list pagination (`page`, `limit`, scoped `X-Total-Count`). Invalid or expired credentials return 401. Insufficient authority returns 403, inaccessible object IDs return 404, conflicting unique or stale review state returns 409, and invalid input returns 422. Authenticate using the principal specified for each route. A recognized app credential on an unsupported operation fails closed.

## App and installation principals

| Method and path | Principal | Input and success response |
| --- | --- | --- |
| GET /app | Signed app assertion | 200 app profile, permissions, events and client ID |
| GET /app/installations | Assertion | 200 array of this app’s installations |
| GET /app/installations/{id} | Assertion | 200 own installation with account, state, selection and accepted grant |
| POST /app/installations/{id}/access_tokens | Assertion | Optional JSON `repository_ids` and `permissions`. 201 with `token`, `expires_at` and granted permissions |
| GET /installation/repositories | Installation token | 200 object with `total_count` and paged `repositories`, bounded by issuance and current coverage |
| DELETE /installation/token | Installation token | 204 revokes this token |
| POST /app-manifests/{code}/conversions | One-time code | 201 with `id`, `slug`, `client_id`, `client_secret`, `webhook_secret`, `pem`. Unknown, expired and spent codes give 404 |

Send assertions as Bearer JWTs with RS256 and `kid` equal to the key fingerprint displayed for the key (lowercase hex SHA-256 of its DER SubjectPublicKeyInfo). Require `iss` identifying that key's App ID and integer Unix `iat` and `exp`; require positive validity of at most 600 seconds and at most 60 seconds clock tolerance at either boundary. Check the active key and app state on each use. Apply `Cache-Control: no-store` to credential responses and redact credential-bearing URLs from logs.

Installation tokens are opaque Bearer credentials. Omitted issue filters select the full current approved scope. Explicit filters select a subset. Reject any out-of-scope item as a single validation error. For a supplied permissions object, omitted resources grant none, and metadata stays readable on covered repositories. Permission names are `contents`, `issues`, `pull_requests`, `statuses`, `checks`, `releases`, `packages`, `metadata` and `members`. Accept none/read/write except fixed read metadata and none/read organization members. Check member access only on the installed organization.

## Management

Here `{apps}` means either `/user/apps` for the authenticated personal owner or `/orgs/{org}/apps` for an organization owner. `{installs}` means `/user/installations` or `/orgs/{org}/installations` with the corresponding account owner. Use human authentication with the matching Gitea user or organization management scope. Refuse app-issued credentials on management routes. Public-read-only tokens cannot administer private resources.

| Method and path | Input and success response |
| --- | --- |
| GET / POST {apps} | List owned profiles (200), or create from registration fields (201 profile with client credentials once) |
| GET / PATCH / DELETE {apps}/{id} | Inspect (200), update supplied fields only (200), or delete and end all grants (204) |
| GET / POST {apps}/{id}/keys | 200 key fingerprints and creation dates, or 201 new fingerprint and one-time PEM |
| DELETE {apps}/{id}/keys/{fingerprint} | 204. Subsequent assertions using the key fail |
| GET {apps}/{id}/deliveries | 200 scoped recent delivery results |
| POST {apps}/{id}/deliveries/{uuid}/attempts | 202 when replay accepted, subject to current scope |
| GET / POST {installs} | 200 covered registrations or 201 installation. Create with app ID, reviewed grant revision and explicit selection |
| GET / PATCH / DELETE {installs}/{id} | 200 detail, 200 updated repository selection, or 204 uninstall |
| PUT / DELETE {installs}/{id}/suspended | 204 suspend or restore |
| PUT {installs}/{id}/approval | Approve the displayed revision, 204. An outdated revision returns 409 for another review |

Registration fields are `name`, `slug`, `homepage_url`, `description`, `logo_url`, `webhook_url`, write-only `webhook_secret`, `webhook_active`, `callback_urls`, `visibility` (public/private), `permissions` and `events`. A selection is `repository_selection` (all/selected) plus `repository_ids` for selected. Validate the entire set against the account. Foreign IDs fail atomically. Updated grants expose accepted and requested revisions, permissions and subscriptions so owners can review the difference. Only site admins see installation counts.

## Repository and delegated operations

| Method and path | Contract |
| --- | --- |
| POST /repos/{owner}/{repo}/statuses/{sha} | Existing status API, 201. Installation needs statuses write on this repository |
| POST /repos/{owner}/{repo}/check-runs | Checks write. Create with name, head_sha, status and optional conclusion. 201 includes run ID, app identity and repository commit |
| PATCH /repos/{owner}/{repo}/check-runs/{id} | Publishing app with checks write. Update status/conclusion, 200 |
| GET /repos/{owner}/{repo}/check-runs/{id} | Checks read or eligible human repository reader, 200 basic check run |
| GET /repos/{owner}/{repo}/commits/{ref}/check-runs | Same read authority, 200 paged runs for resolved commit |

A run progresses from queued to in_progress to completed, allowing direct completion. Completion requires a conclusion (success, failure, cancelled or timed_out). Only a successful applicable run satisfies its required check. Retain existing explicit branch bypass semantics and validate coverage before checking bot allowlists.

Use the existing web OAuth authorization-code exchange at `/login/oauth/authorize` and `/login/oauth/access_token`. Require an approved callback and consent, echo caller state and use existing PKCE support. Denial grants nothing. Refresh and revoke through the existing OAuth token exchange and grant management. App-linked token responses use the app lifetime (default eight hours) and a 30-day refresh grant. Validate consent, current user access and live installation authority on every delegated operation. Display user and “via <app>” for API commits, issues, comments, releases and reviews.
