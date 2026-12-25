# Proposed Gitea Apps interfaces

## REST v1

Paths below follow /api/v1. Use JSON, GET 200, POST creation 201, PATCH 200 with optional fields, PUT/DELETE 204. Lists accept page and limit and return X-Total-Count after filtering. Use 401 for invalid credentials, 403 for denied actions, 404 for invisible resources, 409 for conflicts and 422 for field or scope errors. Secret responses use no-store. Document each scheme, example, response and error in Swagger.

| Caller | Method and path | Contract |
|---|---|---|
| App proof | GET /app, /app/installations, /app/installations/{id} | Own identity and installations only |
| App proof | POST /app/installations/{id}/access_tokens | Optional repositories (names) and permissions map. Return token, expires_at, effective permissions and repository count |
| Installation token | GET /installation/repositories, DELETE /installation/token | Effective repositories or revoke self |
| Delegated token | GET /user/installations/{id}/repositories | Covered repositories readable by the user |
| Conversion code holder | POST /app-manifests/conversions | Body contains code. Return id, client_id, client_secret, webhook_secret and pem once |
| Personal or organization owner | GET, POST /user/apps or /orgs/{org}/apps | List or register using registration fields below. Return client credentials once on creation |
| Same owner | GET, PATCH, DELETE {collection}/{id} | Inspect, update or delete registration |
| Same owner | GET, POST {collection}/{id}/keys and DELETE {collection}/{id}/keys/{fingerprint} | List fingerprints, generate with one-time PEM or remove |
| Organization owner | GET, POST /orgs/{org}/installations | List or install with app_id, repository_selection and repository_ids |
| Organization owner | GET, PATCH, DELETE /orgs/{org}/installations/{id} | Inspect, replace selection atomically or uninstall |
| Organization owner | PUT, DELETE /orgs/{org}/installations/{id}/suspended | Suspend or restore locally |
| Checks writer | POST /repos/{owner}/{repo}/check-runs, PATCH .../check-runs/{id} | Create with name and head_sha, update status and conclusion |
| Checks reader | GET /repos/{owner}/{repo}/commits/{sha}/check-runs | Runs for this commit |

Use bearer RS256 JWT with numeric app ID encoded as iss string, kid as hex fingerprint, iat and exp required, positive lifetime ≤600 seconds and 60 seconds clock tolerance. Verify against the issuer's active key. Proofs have no repository rights. Reject whole invalid token requests. Empty repositories means zero. Example narrowed body:

```json
{"repositories":["alpha"],"permissions":{"releases":"write"}}
```

Accept installation or delegated bearer tokens on mapped REST routes and as HTTP Basic passwords for Git, LFS and supported registry clients. Preserve parent credential identity and expiry in derived tickets. Require contents read for fetch/download and write for push/upload, packages read/write for linked registry resources and the corresponding permission for each API operation. Deny unmapped operations even for public resources. Apply push, merge and bypass rules after scope checks.

Use existing /login/oauth/authorize and /login/oauth/access_token with authorization_code and refresh_token. Require registered redirect, client authentication at exchange and first-use consent. Refusal yields access_denied. Never issue on cancellation. Show and revoke grants in user settings. Render delegated commits, issues, comments, releases and reviews as user via app.

## Browser and events

- Personal and organization Apps settings accept name, slug, homepage, description, upload or logo_url, public, callbacks, hook_url, hook_active, secret, permissions and events. Show app ID, bot account, key fingerprints and Recent deliveries with outcomes and replay to owners only.
- POST /apps/new or /org/{org}/apps/new accepts a website form with JSON manifest containing the same public settings plus redirect_url and default_permissions/default_events. Derive slug from name. Require sign-in and owner rights. Preview escaped fields, errors and destination, mask secrets and require CSRF-protected confirmation. Redirect with code only to the reviewed URL.
- Normalize logos to 256×256 locally. Enforce configured bytes, ten seconds total and five redirects with instance egress policy including approved internal hosts. Preserve prior image on failure. Show available status, content type and sanitized public text from at most the first 2048 bytes. Suppress private, binary and sensitive content.
- /apps lists public entries. /apps/{slug} supports direct review. Private installs require owning account. Show permissions, events and explicit all current/future or selected repositories. Confirm as target owner and append installation_id to first registered callback if present. Repository Apps settings show covering installations and request action for admins. Account owners manage selection and lifecycle. Site admin Apps page alone shows installation counts and global controls.
- Notify each installation's owners in-app and by email with old/new permission and event values. Mark changed lines Updated. No reapproval. Visibility applies to future installs.
- Send standard JSON plus installation.id and installation.account. X-Gitea-Signature is hex HMAC-SHA256 over exact body bytes. Support push, create, delete, pull_request, pull_request_review, issues, issue_comment, release, status, check_run, repository and member. Require active hook and subscription, repository coverage or members read for account events. Retry and replay only while eligible.
- Always send installation created/deleted/suspended and repository added/removed notices to configured destinations independent of subscriptions and ordinary hook activation. Lifecycle notices alone survive suspension. Global feature disablement stops all dispatch and app operations.
- Proposed [apps] defaults are ENABLED=true, ALLOW_PERSONAL_REGISTRATION=true, MAX_PER_OWNER=100, INSTALLATION_TOKEN_LIFETIME=1h (hard maximum), USER_TOKEN_LIFETIME=8h and MAX_LOGO_SIZE=1048576 bytes. Personal registration switch applies to creation only.
