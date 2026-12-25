# Gitea Apps interface contract

Proposed REST paths are relative to `/api/v1`. Use Gitea JSON errors, pagination and Swagger security declarations. GET and PATCH return 200, creation 201 and successful empty actions 204. Use 401 for invalid credentials, 403 for insufficient authority, 404 for hidden or foreign objects, 409 for state conflicts and 422 for invalid fields or scope expansion. Never cache credential responses.

## Registration and installation

Let B be `/user` or `/orgs/{org}`. Require a signed-in owner or equivalent authorized human API credential. App credentials cannot manage registrations.

| Method and path | Input and result |
| --- | --- |
| GET, POST B/apps | List owned registrations or create from registration fields. Creation returns id, slug, bot, client_id and one-time client_secret. |
| GET, PATCH, DELETE B/apps/{id} | Read, edit supplied settings or retire. Keep slug and bot identity stable. Never echo secrets on reads. |
| GET, POST B/apps/{id}/keys and DELETE B/apps/{id}/keys/{fingerprint} | List public metadata, generate with one-time private_key PEM, or remove. |
| GET, POST B/installations | List account grants or install with app_id, selection and repository_ids. Return installation id, account, app, selection and suspension flags. |
| GET, PATCH, DELETE B/installations/{id} | Inspect, replace selection atomically or uninstall. |
| PUT, DELETE B/installations/{id}/suspended | Set or clear account suspension. |

Registration fields are name, slug, homepage, description, logo upload, webhook_url, webhook_active, webhook_secret, callbacks, visibility (public/private), permissions and events. Use multipart for uploads. Show the directory at `/apps` and detail at `/apps/{slug}`. Personal and organization Apps settings expose registration, keys and Recent deliveries. Repository Apps settings show coverage and allow admins to notify owners without granting access. Enforce visibility on direct installation. Show account, plain-language levels, events and all including future repositories or selected repositories with count before confirmation. Redirect to the first registered callback with installation_id. Site administration → Apps controls independent global holds. Notify every affected owner by email and in Gitea and show old and new values marked Updated even for removals.

## Credential boundaries

- Bearer RS256 JWT only for GET `/app`, GET `/app/installations`, GET `/app/installations/{id}` and POST `/app/installations/{id}/access_tokens`. Require kid as lowercase hex fingerprint, iss as decimal app ID, iat and exp in epoch seconds, lifetime 1–600 seconds and at most 60 seconds clock skew. Verify active key ownership every time.
- Issuance accepts optional repositories (names in the account) and permissions map. Omission inherits full corresponding scope. Explicit lists replace defaults and omitted levels in a supplied map mean none except metadata. Return token, expires_at, permissions and repository count. GET `/installation/repositories` lists effective repositories and DELETE `/installation/token` revokes the presenting bot token.
- Use existing `/login/oauth/authorize` and `/login/oauth/access_token` code and refresh flows with exact registered redirect URI, state and first-use consent. Denial yields access_denied. Revocation in user settings invalidates both credentials. GET `/user/installations/{id}/repositories` and ordinary repository lists filter by current intersection. Render “via {app name}” beside the human on API commits, issues, comments, reviews and releases.
- Accept access tokens as REST bearer or HTTP password with actor username where supported. Preserve grant identity in LFS and package protocol tokens. Require covered repository for every resource, including public repositories. Metadata read is implicit. Contents (including Git, tags and LFS), issues, pull_requests, statuses (including checks), releases and packages allow none/read/write. Write includes read. Members allows none/read for the installed organization only. Require each relevant level for compound actions.
- POST `/repos/{owner}/{repo}/check-runs` takes name, head_sha and status. PATCH the returned ID under the same path with status and conclusion. Require statuses write, expose stable app-qualified required contexts and preserve all other protection checks. Repository admins can select covering bots for push, merge and bypass lists. Recheck coverage before honoring entries.

## Manifest

Signed-in POST to `/user/settings/apps/new` or `/org/{org}/settings/apps/new` accepts a manifest JSON form field with registration settings, logo_url instead of upload, return_url and default permissions and events. Derive and display slug from name if absent. Generate secrets locally. External submission only opens an escaped preview. Bind CSRF-protected confirmation to the displayed values. Redirect with code alone. POST `/app-manifests/{code}/conversions` without additional credentials returns id, client_id, client_secret, webhook_secret and private_key once. Redact this path from logs. Reject invalid, spent and expired codes uniformly.

Validate destination at every connection and redirect, five redirects maximum, ten seconds total, bounded byte stream and safe image decode. Store a local 256×256 image. Keep the previous logo on failure. Display safe field values and permitted response status, content type and up to 2 KiB of escaped, non-sensitive text. Explain withheld content. Errors disable confirmation.

## Webhooks and settings

Deliver existing Gitea JSON plus installation.id and installation.account. Sign exact bytes with HMAC-SHA256 hex in X-Gitea-Signature. Gate push/create/delete by contents, pull request/review by pull_requests, issues/comments by corresponding issue or PR access, release by releases, commit status/check run by statuses, repository by metadata and member by members. Require read and current subscription, enabled destination and eligible scope at enqueue and send, including replay. Limit fields to permitted data. Installation created/deleted/suspended/resumed and repository additions/removals carry lifecycle identifiers and changes only. Bypass subscription and ordinary pauses subject to destination policy and global enablement.

Proposed [apps] settings default ENABLED and ALLOW_PERSONAL_REGISTRATION to true, MAX_APPS_PER_OWNER to 100, MAX_LOGO_SIZE to 1048576 bytes, INSTALLATION_TOKEN_LIFETIME to 1h (reject longer), USER_TOKEN_LIFETIME to 8h. Refresh lasts 30 days. Disabling personal creation leaves organization creation and existing apps intact. Disabling Apps blocks all app flows and sends while unrelated OAuth2 continues.
