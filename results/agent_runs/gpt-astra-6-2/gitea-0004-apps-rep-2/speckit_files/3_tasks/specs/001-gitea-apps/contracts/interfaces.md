# Gitea Apps interface contracts

These proposed interfaces target 1.29. Paths in the REST tables are relative to `/api/v1`. Publish their operation IDs, credential requirements, request and response types, errors and pagination in Gitea's generated Swagger reference. The checkout's existing route composition and webhook headers are defined in `routers/api/v1/api.go`, `routers/web/web.go` and `services/webhook/deliver.go`. The app, installation and conversion routes follow GitHub Apps conventions. A scoped bot shared across HTTP clients has precedent in GitLab. [GitHub Apps REST](https://docs.github.com/en/rest/apps/apps) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)

## Principals and objects

| Principal | Presentation and scope |
| --- | --- |
| App | `Authorization: Bearer <app-jwt>`. Accept only RS256, with decimal App ID in `iss`, registered SHA-256 fingerprint in `kid`, and validated `iat` and `exp` no more than ten minutes apart. Allow 60 seconds of clock tolerance. Resolve the active key under this app on every call. |
| Installation | `Authorization: token <installation-token>` on REST. Use the bot login and token as the password on Git HTTP, LFS and package paths accepting Basic PAT authentication. Preserve the installation context through protocol-specific exchanges. Act as the bot within one installation. |
| Delegated user | Existing OAuth bearer token. The human's current rights, an active covering installation's approved permissions, current app permissions and user consent must all permit the action. |
| Registration or installation manager | Existing authenticated user mechanisms with applicable management scope and current ownership of the specific personal account or organization. App credentials never confer these management rights. |
| Manifest vendor | Single-use conversion code alone. Redact the code from request logs and telemetry. |

An app response contains `id`, `slug`, `name`, `description`, `owner`, `bot`, `url`, local `avatar_url`, `public`, `permissions` and `events`. Return webhook configuration and callback URLs only in authorized management views. Return each newly issued secret only at its handoff, with `Cache-Control: no-store`. Installation responses contain `id`, `app_id`, `account`, `repository_selection`, approved permissions and events, pending changes and suspension state.

Permission keys are `metadata` (always read), `contents`, `issues`, `pull_requests`, `statuses` (commit statuses and checks), `releases`, `packages` and `members` (organization only). Optional permissions accept `none`, `read` and `write` except `members`, whose maximum is `read`. Reject unknown categories, events and invalid levels. Missing optional registration permissions confer no access.

## App and installation REST

| Method and path | Request and successful result |
| --- | --- |
| GET /app | App JWT. 200 app identity. |
| GET /app/installations | App JWT. 200 paginated array of this app's installations. |
| GET /app/installations/{id} | App JWT. 200 installation for this app. |
| POST /app/installations/{id}/access_tokens | App JWT. Optional JSON `repositories` (account-local repository names) and `permissions` map. 201 with `token`, UTC `expires_at` and effective `permissions`. |
| GET /installation/repositories | Installation token. 200 with `total_count` and paginated `repositories` using Gitea repository representations visible under the effective grant. Filter before counting or paginating. |
| DELETE /installation/token | Installation token. 204. Subsequent use fails authentication. |
| POST /app-manifests/{code}/conversions | No session or body required. 201 with `id`, `client_id`, `client_secret`, `webhook_secret` and `pem`. Unknown, expired and spent codes return 404. |

Omitting either narrowing field inherits that part of the current approved grant. An explicit empty repository array grants zero repositories. A provided permission map grants only its named optional categories plus mandatory metadata. Reject the entire request on any inaccessible name or excessive permission. The token's issue-time ceiling never grows. Enforce later removals, transfers, uninstall and suspensions on every protected operation. Adding a repository back or resuming an installation requires fresh credentials for the restored access. Git push and release creation must still satisfy branch and tag rules. For owner-scoped package endpoints resolve an authorized repository association before granting access. Deny operations whose resource or required capabilities cannot be determined.

## Owner REST

Substitute `/user` or `/orgs/{org}` for `{account}`. Personal routes always refer to the authenticated user. Organization routes require an organization owner. Registration owners and installation owners can be different people.

| Method and path | Request and successful result |
| --- | --- |
| GET, POST {account}/apps | List owned registrations (200), or create (201). Creation accepts registration fields, checks the owner limit and returns app identity with new client credentials. |
| GET, PATCH, DELETE {account}/apps/{id} | Inspect (200), edit specified registration fields (200), or delete (204). PATCH permission and event sets replace their submitted sets. |
| GET, POST {account}/apps/{id}/keys | List active public fingerprints (200) or create a key (201) with one-time PEM and fingerprint. |
| DELETE {account}/apps/{id}/keys/{key_id} | 204 after invalidating the key. |
| GET {account}/apps/{id}/deliveries | 200 paginated recent attempts, with installation ID, event, timestamp and outcome. |
| POST {account}/apps/{id}/deliveries/{delivery_id}/redeliver | 202 when an eligible attempt is queued. Recheck eligibility when sending. |
| GET, POST {account}/installations | List (200) or confirm installation (201) using `app_id`, reviewed grant version and selection. Enforce the same visibility, account and approval rules as the web form. |
| GET, DELETE {account}/installations/{id} | Inspect (200) or uninstall (204). |
| PATCH {account}/installations/{id}/repositories | Replace selection with `repository_selection: all\|selected` and, for selected mode, `repository_ids` belonging to the account. 200 updated installation. |
| PUT, DELETE {account}/installations/{id}/suspended | Suspend or resume locally (204). Site suspension remains authoritative. |
| POST {account}/installations/{id}/approvals | Accept the reviewed pending grant version (200). A concurrent edit requires reviewing the new diff. |

Use Gitea's JSON error envelope. Return 401 for invalid credentials, 403 for insufficient capability or suspension, 404 for inaccessible foreign objects, 409 for collisions, exhausted limits or stale confirmations and 422 for invalid input. Successful lists support Gitea's page and limit parameters. Repeated creation or narrowing failures must leave no partial object or credential.

## Checks and attribution

Use the existing status writer at `POST /repos/{owner}/{repo}/statuses/{sha}`. Add `POST /repos/{owner}/{repo}/check-runs` (201), `PATCH /repos/{owner}/{repo}/check-runs/{id}` (200) and `GET /repos/{owner}/{repo}/commits/{ref}/check-runs` (200 paginated). A run identifies its name, commit SHA, status, optional conclusion, repository and producing app. Set the producer from the authenticated context. Only the producing app can update its run, within live coverage and with statuses write. Support queued, in-progress and completed states. Require a conclusion on completion. Only a successful result for the required name, producer and current head SHA satisfies its protected-branch check. Keep existing required status contexts and independent merge gates effective.

For delegated API-created commits, issues, comments, releases and reviews, retain the authorizing user and expose a `via_app` summary with ID and display name for history views. Installation actions show the bot as author. On protected-branch settings list covering bots for push, merge and bypass. Recheck coverage when applying each rule.

## Browser and OAuth flows

- Public directory lists public registrations. Installation confirmation shows the app, target account, permissions, event subscriptions, and either all current and future repositories or a selectable list owned by that account. Redirect after commit to a registered callback with `installation_id`. A direct private-app link still requires the owning account.
- Personal and organization settings offer registration, one-time key download, editable settings, recent deliveries, and installation management. A change review displays the old and requested lines marked “Updated”. Deliver the same diff to installation owners through email and in-app notifications. Approved work continues during review. Removed subscriptions stop immediately.
- Repository settings show covering installations to repository admins and let them request an installation. An owner notification links to review. Sending a request grants nothing. Site admin Apps lists registrations, installation counts and site suspension controls.
- Vendor submits a form field `manifest` containing JSON to `/user/settings/apps/new` or `/org/{org}/settings/apps/new`. Accept `name`, `url`, `description`, `logo_url`, `hook_attributes.url`, `hook_attributes.active`, `redirect_url`, `callback_urls`, `public`, `default_permissions` and `default_events`. Stage an owner-bound preview. Require an authenticated, CSRF-protected confirmation tied to those reviewed values. Commit the app, bot, first key and single-use handoff before redirecting to the validated `redirect_url` with `code`. The code expires in ten minutes.
- Show errors inline with safe submitted values. Serve preview and final logos locally. Fetch within the configured byte limit and a single ten-second budget. Revalidate instance outbound policy at each destination across up to five redirects, including explicitly approved artifact hosts. Show status, content type and at most 2 KB of escaped, safe response text where permitted. For private or unsafe responses show a reason without response content. Invalid logos never become an app avatar.
- Reuse `/login/oauth/authorize`, the existing consent form and `/login/oauth/access_token` for authorization-code exchange and refresh. Require registered callback matching and explicit user grant. Default app access lifetime is eight hours and refresh lifetime is 30 days. Revoking consent in settings invalidates delegated access and refresh immediately. Independent installation tokens continue to work.

## Webhook delivery

POST application/json to the registration's single enabled destination. Preserve repository payload fields, adding `"installation":{"id":42,"account":{"id":7,"login":"acme","type":"Organization"}}` to identify the installation and installing account. Reuse delivery UUID, event and event-type headers. `X-Gitea-Signature` is the hex HMAC-SHA256 of the actual body bytes with the registered webhook secret.

Ordinary subscriptions cover push, create, delete, pull request, pull request review, issues, issue comment, release, status, check run, repository and member event families. Map existing concrete event variants into those subscriptions, retaining their existing event headers. Member events require the matching organization and approved members read. Check live coverage, subscription, app and installation state at enqueue, dispatch and redelivery, including for previously queued attempts. Resume admits future events only.

Emit `installation` with action `created`, `suspended` or `deleted`, and `installation_repositories` with action `added` or `removed` and affected repository summaries. Capture the minimal account, installation and change details at mutation time so removal or deletion can still be delivered. Lifecycle notifications bypass subscription and ordinary repository-coverage filtering. Disabling the destination suppresses every send. Preserve Gitea's existing delivery queue and retry semantics, record response status or transport error and show redelivery outcomes to registration owners.
