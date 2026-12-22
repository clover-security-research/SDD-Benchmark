# Contract: Web UI routes and pages

All pages are Go templates under `templates/`. Routes are registered in `routers/web/web.go` behind an `appsEnabled` middleware, which returns `404` when `[apps] ENABLED = false`.

## App owner (registration and settings)

User routes are under `/user/settings/apps` and org routes under `/org/{org}/settings/apps`. Both use the shared handlers in `routers/web/user/setting/apps_common.go`, following the `OAuth2CommonHandlers` pattern.

| Route | Page |
|---|---|
| `GET …/apps` | Owned apps list, plus a "New app" button. The button is hidden for users when `ALLOW_USER_APPS = false` |
| `GET/POST …/apps/new` | Registration form: name, homepage, description, logo upload or URL, webhook URL/secret/active, callback URLs, permissions (select per category), events (checkboxes), visibility |
| `GET/POST …/apps/{slug}` | General settings (same fields). After create, a flash shows the App ID, client ID and client secret once |
| `POST …/apps/{slug}/keys/new` | Generates a key and responds with a `.pem` download, once |
| `POST …/apps/{slug}/keys/{id}/delete` | Deletes a key |
| `POST …/apps/{slug}/client_secret`, `…/webhook_secret` | Regenerate a secret, shown once |
| `GET …/apps/{slug}/advanced` | Recent deliveries (reuses `repo/settings/webhook/history.tmpl`) and the danger zone (delete) |
| `POST …/apps/{slug}/deliveries/{uuid}/replay` | Redeliver |
| `GET …/apps/{slug}/installations` | Installations of this app (owner view: account, date, suspended), with the install count |

## Directory and install flow

| Route | Page |
|---|---|
| `GET /explore/apps` | App directory: public apps with search (tab next to Repositories, Users and Organizations) |
| `GET /apps/{slug}` | Public app page: logo, description, homepage, **Install** button. Private apps are visible only to their owner |
| `GET /apps/{slug}/installations/new` | Pick an account: accounts where the user is owner, with already-installed ones linking to the existing installation (AS-2.6) |
| `GET /apps/{slug}/installations/new/{owner}` | Consent screen: every permission and event in plain language; *All repositories* / *Selected repositories* with a repository picker (existing repo search endpoint) |
| `POST /apps/{slug}/installations/new/{owner}` | Installs, then redirects with 303 to the first registered callback URL with `?installation_id=<id>&setup_action=install` (FR-012) |

## Installation management (account owners)

User routes are under `/user/settings/installations` and org routes under `/org/{org}/settings/installations`. Each has a navbar entry **Installed apps**, with a badge showing the number of pending permission requests and app requests.

| Route | Page |
|---|---|
| `GET …/installations` | Installed apps, pending permission requests, and app requests from repository admins |
| `GET/POST …/installations/{id}` | Permissions and events with lines marked **Updated** and an **Accept new permissions** button; repository selection editor; **Suspend** / **Unsuspend**; **Uninstall** (confirm modal) |

## Repository admins

| Route | Page |
|---|---|
| `GET /{owner}/{repo}/settings/apps` | New repository settings tab **Apps**: installations covering this repository, plus a "Request an app" form (app slug search) |

Branch protection (`templates/repo/settings/protected_branch.tmpl`): the push, merge and bypass user pickers also list the bots of apps whose active installation covers the repository.

## Manifest flow

| Route | Behaviour |
|---|---|
| `POST /-/apps/manifest` (`?org=<name>` optional; form fields `manifest`, `state`) | Accepts cross-origin posts and needs no sign-in. Stores the manifest for 1 hour and redirects with 303 to the confirmation page. Nothing is created |
| `GET /-/apps/manifest/{id}` | Requires sign-in; after sign-in the user returns here. Shows every field as it will be created, the fetched logo or download error (status, content type, reason), and per-field problems with the received value. **Create app** is disabled while there are problems |
| `POST /-/apps/manifest/{id}` | CSRF-protected. Creates the app, bot and first key, then redirects with 303 to `redirect_url?code=<code>&state=<state>` |

Manifest JSON fields:

- `name`
- `url`
- `description`
- `logo_url`
- `hook_attributes{url, active}`
- `redirect_url`
- `callback_urls[]`
- `public`
- `default_permissions{}`
- `default_events[]`

## Site administration

| Route | Page |
|---|---|
| `GET /-/admin/apps` | Under "Integrations" in the admin navbar: every app with owner, visibility, install count and suspension state |
| `POST /-/admin/apps/{id}/suspend`, `…/unsuspend` | Instance-wide toggle |

## Attribution and identity rendering

- The author line of issues, comments, reviews and releases shows a small "via <app name>" label (linking to `/apps/{slug}`) when `via_app_id` is set.
- Bot accounts use the existing "bot" type label. The bot profile page links to its app.
