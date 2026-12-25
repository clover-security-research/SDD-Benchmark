# Gitea Apps interface contracts

These are proposed Gitea 1.29 operations. Paths in the REST tables are relative to `/api/v1`. Publish the methods, security requirements, request and response types, pagination and errors through the existing Swagger generation workflow. The app and installation route families follow GitHub's separation of the two identities. GitLab also scopes bot credentials across API and Git operations. [GitHub Apps](https://docs.github.com/en/rest/apps/apps) · [GitHub installations](https://docs.github.com/en/rest/apps/installations) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)

## App and installation credentials

| Method and path | Caller and input | Success |
| --- | --- | --- |
| GET `/app` | App assertion in the Bearer header | 200, app ID, slug, owner, requested permissions and events |
| GET `/app/installations` | App assertion, optional Gitea `page` and `limit` | 200, paginated installations of this app |
| GET `/app/installations/{id}` | App assertion | 200, installation ID, account, selection mode, approved permissions/events and suspension state |
| POST `/app/installations/{id}/access_tokens` | App assertion, JSON with optional `repositories` (names within installed account) and `permissions` | 201, one-time `token`, RFC 3339 `expires_at`, effective permissions and selection |
| GET `/installation/repositories` | Installation bearer, optional page and limit | 200, `total_count` and `repositories` filtered before pagination |
| GET `/user/installations/{id}/repositories` | Delegated user bearer for the installed app, optional page and limit | 200, readable repositories within current approved coverage |
| DELETE `/installation/token` | Current installation bearer | 204, token immediately unusable |
| POST `/app-manifests/{code}/conversions` | Bearer of the unexpired single-use conversion code in the path | 201, `id`, `client_id`, `client_secret`, `webhook_secret`, `pem` for precisely the confirmed registration |

Validate the RS256 signature against the issuer app's active key named by the SHA-256 fingerprint in `kid`. Use the same lowercase hexadecimal SHA-256 digest of DER SubjectPublicKeyInfo in the key list, download receipt and header so clients can select and verify the key locally. Require `iss` (app ID), `iat` and `exp` with a positive validity interval of at most ten minutes and 60 seconds of clock tolerance. App assertions authenticate only the app operations above. Key deletion immediately ends acceptance of that key. Credential-bearing responses use `Cache-Control: no-store`. Redact conversion codes in request logging as well as secrets in response and audit logs.

Omitting a narrowing field takes the full approved grant for that dimension at issuance. A supplied list restricts repositories to exactly the named set. A supplied permission map grants only the specified levels plus mandatory metadata read. Reject unsupported values, unknown repositories and requests beyond approval atomically with 422. Later additions to the installation require a fresh token. Repository removal or transfer, uninstall, expiry, revocation, instance disable and local or global suspension take effect at the next request. Resumption permits fresh tokens only. Lifetimes come from instance config, with one hour the installation maximum.

Return 401 for absent, invalid or expired credentials, 403 for insufficient authority on a visible resource, and 404 for foreign or hidden objects, including another app's installation. Reject replayed or expired conversion codes identically. Set X-Total-Count on paginated collections after applying authorization filters. Use existing Gitea API error envelopes. Never fall back to another credential type or public access after accepting an app credential for evaluation.

## Owner operations

For app registration management, `{apps}` denotes either `/user/apps` for the authenticated personal owner or `/orgs/{org}/apps` for an authenticated organization owner. Apply the same owner, instance configuration and quota checks as settings. Require an authorized human credential for management, including organization installation management.

| Method and path | Request | Success |
| --- | --- | --- |
| GET / POST `{apps}` | List, or submit registration fields | 200 paginated registrations, or 201 app with initial client credentials |
| GET / PATCH / DELETE `{apps}/{id}` | Read, change supplied fields, or delete app and end all installations and grants | 200 owner view, 200 updated app, or 204 |
| GET / POST `{apps}/{id}/keys` | List active keys, or generate a key | 200 public fingerprints, or 201 fingerprint and one-time private PEM |
| DELETE `{apps}/{id}/keys/{fingerprint}` | Remove specified key | 204 |
| GET / POST `/orgs/{org}/installations` | List, or confirm `app_id`, reviewed revision and repository selection | 200 paginated installations, or 201 installation |
| GET / PATCH / DELETE `/orgs/{org}/installations/{id}` | Inspect, replace selection or explicitly approve a reviewed revision, or uninstall | 200 installation, 200 updated installation, or 204 |
| PUT / DELETE `/orgs/{org}/installations/{id}/suspended` | Suspend or resume installation | 204 |

Registration accepts name, slug, description, homepage, logo, webhook URL/active/secret, callback URLs, public visibility, permissions and events. Omit credentials from lists and ordinary reads. A duplicate slug, exceeded quota, third key or stale approval revision returns a conflict without replacing existing state. An installation accepts `repository_selection` of `all` or `selected` with repository IDs belonging to that account. A private app requires matching installation and registration owners.

## Resource authorization and attribution

| Permission | Operations within a covered repository or account |
| --- | --- |
| `metadata` | Always read. Discover covered repositories and basic identity. |
| `contents` | Read/write files, refs and API commits. Git fetch and LFS download require read. Git push and LFS upload require write. |
| `issues`, `pull_requests` | Read/write corresponding objects, reviews and comments according to the parent object's type. |
| `statuses` | Read/write commit statuses and check runs. |
| `releases` | Read/write releases. Creating a tag as part of publishing additionally requires contents write. |
| `packages` | Read/write packages whose linked repository belongs to the installation and credential. Filter listings and deny operations whose repository scope cannot be established. |
| `members` | Read organization membership of the installation account. Write is invalid. |

All optional permissions default to none. Apply operation checks to each resource, list, protocol handshake and follow-up request including LFS and registry transfers. Enforce native repository rules, unit enablement and branch protection. An unclassified operation is unavailable to app credentials. Git HTTP accepts the installation token as the password using the bot login. Each supported package protocol preserves its existing authentication exchange while binding derived authorization to the same effective installation.

Use existing `/login/oauth/authorize`, `/login/oauth/grant` and `/login/oauth/access_token` for explicit user consent, code exchange and refresh. Respect the registered callback and OAuth state. Denial returns the OAuth access-denied result and creates no grant. App-linked access defaults to eight hours and refresh to 30 days. A user can revoke in settings. User repository discovery intersects current readable repositories and active installation coverage. Each delegated write requires the user's current right and the installation's approved right. Persist and render the human author with “via <app>” for API commits, issues, comments, releases and reviews. Installation actions show the app bot.

Under `/repos/{owner}/{repo}`, retain `POST /statuses/{sha}` and add `POST /check-runs`, `GET/PATCH /check-runs/{id}` and `GET /commits/{ref}/check-runs`. A create takes name, commit SHA and status (queued, in_progress or completed). A completed check requires a conclusion such as success or failure. Return 201 on creation, 200 on read/update. Bind producer identity on the server and permit updates only by the producing app with current write access. A required app check matches its configured app, name and exact head SHA. A pending, failed or missing required check blocks normal merge. Push, merge and bypass allowlists may include a covering bot and still require underlying write rights.

## Settings, manifest and installation flow

- Personal and organization Apps settings expose registration, keys, installation selection and suspension. Public directory and direct app links lead to account selection and a review showing permission levels, events and all/selected repositories. On confirmation redirect only to a registered callback with `installation_id`.
- Repository settings show covering installations. An admin may submit a request that notifies the account owners. Site administration shows counts and offers app-wide suspension. Permission and event changes send installation owners email and in-app notifications. Mark changed lines “Updated” and require approval of the displayed revision for expansions.
- A developer site submits a form field `manifest` containing JSON to the signed-in personal or organization registration preview. Parse `name`, `url`, `description`, `logo_url`, `hook_attributes.url`, `hook_attributes.active`, `redirect_url`, `callback_urls`, `public`, `default_permissions` and `default_events`. A preview makes no registration. Confirm via a CSRF-protected owner action and redirect to the reviewed conversion redirect URL with a code valid for ten minutes. Bind confirmation to the exact reviewed settings.
- Apply the same logo policy on preview and edit, validating the initial destination and each of up to five redirects under the instance outbound policy. Enforce a ten-second total timeout and configured byte limit. Render the 256 × 256 local avatar. Report field-specific errors beside submitted values with secrets masked. For permitted HTTP responses display status, content type and at most 2 KiB of escaped, safe diagnostic text. For blocked destinations return only the policy error.

## App event receiver

POST the existing Gitea webhook JSON fields plus `installation: {id, account}`, with the account represented by its ID, login and type. Preserve existing event names/grouping and delivery identifiers in `X-Gitea-Event`, `X-Gitea-Event-Type` and `X-Gitea-Delivery`. The `X-Gitea-Signature` value is the hex HMAC-SHA256 of the exact request body under the app webhook secret.

Subscriptions cover push, create, delete, pull_request, pull_request_review, issues, issue_comment, release, status, check_run, repository and member. Route by installation account and repository coverage, requiring the event subscription and permissions approved for its data. Check pull request visibility and permission for comments on pull requests. Member events require approved organization members read. Check eligibility both when enqueuing and before every dispatch, including retries and manual redelivery.

Installation events use `installation` with actions `created`, `deleted`, `suspended` or `unsuspended`. Selection notices use `installation_repositories` and `repositories_added` or `repositories_removed` with the changed repository identifiers. Capture the affected account and installation at mutation time so deletion notices remain deliverable. Lifecycle delivery bypasses ordinary subscription and coverage checks, subject to receiver enablement, instance Apps enablement and outbound policy. App owners see event, attempt time, outcome and redelivery in Recent deliveries.
