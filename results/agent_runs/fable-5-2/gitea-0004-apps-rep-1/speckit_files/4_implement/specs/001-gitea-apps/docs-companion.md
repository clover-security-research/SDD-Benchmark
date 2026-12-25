# Documentation companion: Gitea Apps

Text for https://gitea.com/gitea/docs, to be published with the feature (FR-060).

## Configuration (`app.ini`)

```ini
[apps]
;; Switch the whole feature off: app pages and endpoints answer 404, app credentials and tokens are refused, no events are sent. Registered apps and installations are kept.
ENABLED = true
;; Let user accounts register apps. When false only organizations can own apps.
ALLOW_USER_APPS = true
;; Lifetime of installation tokens, one hour at most.
INSTALLATION_TOKEN_LIFETIME = 1h
;; Lifetime of user-to-server tokens.
USER_TOKEN_LIFETIME = 8h
;; Apps one user or organization may register, -1 for no limit.
MAX_APPS_PER_OWNER = 100
;; Largest logo accepted from an upload or an address, in bytes.
LOGO_MAX_SIZE = 1048576

[cron.cleanup_apps]
;; Removes expired installation tokens, unconfirmed manifests and old delivery records.
ENABLED = true
SCHEDULE = @midnight
OLDER_THAN = 168h
```

Logos fetched from an address and event deliveries follow `[security] ALLOWED_HOST_LIST` like webhooks do.

## What an app is

An app is registered by a user or an organization under **Settings → Apps**. It gets a bot account named `<slug>[bot]`, a client ID and secret, a webhook secret and up to two private keys. Secrets and keys are shown once.

Account owners install an app on their user account or organization, on all repositories or on selected ones, after reviewing the permissions and events it asks for. When an app later asks for more, nothing changes until an owner approves it; asking for less applies at once.

## Acting as the app

1. Sign a JWT with a private key of the app: algorithm `RS256`, `iss` the app ID, `iat` and `exp` at most 10 minutes apart. It is accepted only on `/api/v1/app/*`.
2. `POST /api/v1/app/installations/{installation_id}/access_tokens` returns an installation token (`gtai_…`, valid one hour). The body may narrow it with `repositories`, `repository_ids` and `permissions`.
3. Use the token as `Authorization: Bearer gtai_…` on the API, or as the password over Git HTTP and LFS (`x-access-token` as user name).

The token reaches the repositories of its installation with the permissions the owner approved, and everything else as an anonymous visitor would. Content it creates is authored by the bot account. `DELETE /api/v1/installation/token` revokes it.

## Acting for a user

The app's client ID and secret work with the OAuth2 authorization code flow at `/login/oauth/authorize` and `/login/oauth/access_token`. The token is limited to what both the user and the app's installations may do, whatever scope was requested. It expires after `USER_TOKEN_LIFETIME`; the refresh token is valid 30 days and is replaced on each use. Users revoke an app under **Settings → Applications**.

## Events

Events of covered repositories are sent to the app's webhook address with the repository webhook payload plus `installation: {id, account}`, signed with the webhook secret like repository webhooks. `installation` and `installation_repositories` events report installs, removals, suspensions and selection changes and need no subscription. Recent deliveries can be listed and redelivered in the app's settings and on `/api/v1/app/hook/deliveries`.

## After an installation

The user is sent to the first callback address of the app with `installation_id` and `setup_action=install`. **The address can be opened by anyone with any value.** Before trusting it, the app must fetch `GET /api/v1/app/installations/{installation_id}` with its own JWT and check the account.

## Creating an app from a manifest

A site posts a form with a `manifest` field (JSON) and an optional `state` to `/-/apps/manifest`. The signed-in user reviews every value and confirms, and is sent to the manifest's `redirect_url` with `code` and `state`. `POST /api/v1/app-manifests/{code}/conversions` returns the app with its secrets and a private key, once, within ten minutes.

Manifest fields: `name`, `url`, `description`, `logo_url`, `hook_attributes {url, active}`, `redirect_url`, `callback_urls`, `public`, `default_permissions`, `default_events`.

## Endpoints

| Credential | Endpoints |
|---|---|
| App JWT | `GET /app`, `GET /app/installations`, `GET /app/installations/{id}`, `POST /app/installations/{id}/access_tokens`, `GET /app/hook/deliveries`, `POST /app/hook/deliveries/{id}/attempts` |
| Installation token | `GET /installation/repositories`, `DELETE /installation/token`, and the repository, organization member and package routes its permissions allow |
| None | `POST /app-manifests/{code}/conversions`, `GET /apps/{app_slug}` |
| User | `/user/installations…`, `/orgs/{org}/installations…`, `GET /repos/{owner}/{repo}/installations` |
| Site administrator | `GET /admin/apps`, `PUT` and `DELETE /admin/apps/{app_slug}/suspended` |

## Administration

**Site Administration → Apps** lists every app with owner, visibility, installations and state, and suspends an app for the whole instance. Registrations, key and secret changes, installations, token issuance, authorizations and suspensions are written to the audit log, never with a secret.
