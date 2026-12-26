# Contract: Web interface and manifest flow

All pages return 404 when `[apps] ENABLED = false`. Every state-changing route is a `POST` behind sign-in and the instance's cross-origin protection, except the manifest submission noted below. Forms use the fetch-action framework.

## Routes

| Path | Who | Purpose |
|---|---|---|
| `/user/settings/apps`, `/org/{org}/settings/apps` | the user / organization owners | list owned apps, **New app** (user list hidden when `ALLOW_USER_APPS = false`) |
| `…/apps/new` | same | registration form |
| `…/apps/{slug}` | same | edit name, homepage, description, logo (upload or address), callback addresses, webhook address / secret / active, permissions, events, visibility; shows App ID, client ID, bot account |
| `…/apps/{slug}/keys` (+ `/{id}/delete`) | same | generate a key (response is the one-time private key download), list fingerprints, delete |
| `…/apps/{slug}/secret` | same | regenerate client secret (shown once) |
| `…/apps/{slug}/deliveries` (+ `/{uuid}/redeliver`) | same | recent deliveries with outcome, redeliver |
| `…/apps/{slug}/delete` | same | delete the app |
| `/user/settings/installations`, `/org/{org}/settings/installations` | the user / organization owners | apps installed on the account |
| `…/installations/{id}` | same | permissions and events (pending lines marked **Updated**, **Accept**), repository selection, **Suspend** / **Unsuspend**, **Uninstall** |
| `/explore/apps` | signed-in users | directory of public apps |
| `/-/apps/{slug}` | signed-in users; private apps only for their owner | app page: description, owner, permissions and events in plain language, **Install** |
| `/-/apps/{slug}/install` | signed-in users | choose an account the user owns (only those are offered), *All* or *Selected repositories*, confirm; an existing installation redirects to its page |
| `/{owner}/{repo}/settings/apps` (+ `/request`) | repository admins | installations covering this repository with their permissions; request a public app |
| `/-/admin/apps` (+ `/{id}/suspend`, `/unsuspend`) | site administrators | all apps with owner and installation count; suspend instance-wide |
| `/user/settings/applications` (existing) | the user | authorized apps appear among authorized applications with **Revoke** |
| Branch protection settings (existing) | repository admins | bots of covering apps selectable in push, merge and bypass allowlists |
| Notifications (existing) | account owners | entries for permission changes, app requests and deleted apps |

After installation the browser is redirected to the app's first callback address with `installation_id=<id>&setup_action=install`.

Issues, pull requests, comments, reviews, releases and API-created commits made with a user-acting token show the user as author followed by a **via <app>** label.

## Manifest flow

### 1. Submission — `POST /-/apps/manifest` or `POST /-/apps/manifest/org/{org}`

Accepted from any origin; the session is not consulted. Form fields: `manifest` (JSON, at most `64 * 1024` bytes), `state` (optional). Response: `303` to step 2. Nothing is created.

```json
{
  "name": "ReleaseDesk",
  "url": "https://releasedesk.example",
  "description": "Cuts releases",
  "logo_url": "https://releasedesk.example/logo.png",
  "hook_attributes": { "url": "https://releasedesk.example/hook", "active": true },
  "redirect_url": "https://releasedesk.example/created",
  "callback_urls": ["https://releasedesk.example/callback"],
  "public": true,
  "default_permissions": { "contents": "read", "releases": "write" },
  "default_events": ["release"]
}
```

### 2. Confirmation page — `GET /-/apps/manifest/{id}`

Requires sign-in (anonymous visitors sign in first and return). For an organization target the user must be an owner, otherwise 404. Shows every value that will be used — including the fetched logo served from Gitea's storage and the address the user will be sent to — as plain text. A field that cannot be used shows the problem next to it together with the received value; **Create app** is disabled until the manifest is resubmitted without problems. A rejected logo shows its reason and does not block creation.

### 3. Confirm — `POST /-/apps/manifest/{id}/confirm`

Same-origin only. Creates the app and its first key, then redirects (`303`) to `redirect_url?code=<one-time code>&state=<state>`.

### 4. Exchange

`POST /api/v1/app-manifests/{code}/conversions`, see [rest-api.md](rest-api.md). The code works once, for ten minutes.

## Logo address messages

Shown next to the logo field in app settings and on the confirmation page; never any part of a response body or headers.

| Situation | Message content |
|---|---|
| destination not allowed by the instance's outbound-request policy (directly or after a redirect) | "This address is not allowed." |
| not an http/https address | "Only http and https addresses are accepted." |
| no connection / timeout after ten seconds | "The address could not be reached." |
| more than five redirects | "Too many redirects." |
| response status other than 200 | HTTP status and declared content type |
| body is not a supported image | declared content type, "not a supported image" |
| body larger than the limit | the configured limit |

## Configuration (`[apps]` in `app.ini`)

| Key | Default | Meaning |
|---|---|---|
| `ENABLED` | `true` | turns the feature on or off |
| `ALLOW_USER_APPS` | `true` | whether ordinary users may register apps under their own account |
| `INSTALLATION_TOKEN_LIFETIME` | `1h` | at most `1h` |
| `USER_TOKEN_LIFETIME` | `8h` | lifetime of user-acting tokens |
| `MAX_APPS_PER_OWNER` | `100` | |
| `LOGO_MAX_SIZE` | `1048576` | bytes accepted for an uploaded or fetched logo |
