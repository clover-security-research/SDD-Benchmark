# Contract: Web UI routes and flows

Server-rendered Go templates. All state-changing requests are same-origin POSTs protected by Gitea's cross-origin protection, except the manifest entry POST (see below). `{owner}` settings exist for users (`/user/settings/...`) and organizations (`/org/{org}/settings/...`) with identical behaviour; only owners of the account may open them. All routes 404 when `[apps] ENABLED = false`.

## App management (owners of the owning account)

| Route | Purpose | FR |
|---|---|---|
| `GET /user/settings/apps`, `GET /org/{org}/settings/apps` | list owned apps, "New app" button (hidden on user accounts if `ALLOW_USER_APPS = false`), limit shown when reached | FR-001 |
| `GET/POST …/apps/new` | registration form: name, homepage, description, logo (URL or upload), webhook URL, secret, active, callback URLs, permissions (per category radio none/read/write), events (checkboxes disabled until required permission read), public/private | FR-002 |
| `GET …/apps/{slug}` | General: App ID, client ID, "Generate client secret" (shown once), edit form | FR-004, FR-005 |
| `POST …/apps/{slug}` | save; permission/event raise triggers owner notification | FR-035 |
| `GET …/apps/{slug}/keys`, `POST …/keys/new`, `POST …/keys/{id}/delete` | list fingerprints/created/last used; generate (browser downloads `<slug>.<date>.private-key.pem` once); delete | FR-006 |
| `GET …/apps/{slug}/deliveries`, `POST …/deliveries/{uuid}/replay` | recent deliveries, redeliver | FR-028 |
| `GET …/apps/{slug}/installations` | installations (account, selection, status) and install count | FR-039 |
| `POST …/apps/{slug}/delete` | delete app (type slug to confirm) | edge cases |

## Manifest flow

| Step | Route | Behaviour |
|---|---|---|
| 1 | `POST /user/settings/apps/manifest`, `POST /org/{org}/settings/apps/manifest` | form fields `manifest` (JSON, ≤ 64 KiB) and optional `state`. Cross-origin allowed, no session required, no side effects, no outbound request. Responds `303` to step 2 with `manifest` base64url-encoded in the query. |
| 2 | `GET …/apps/manifest/confirm?manifest=…&state=…` | requires sign-in (login redirect keeps the URL); refuses non-owners (404). Shows every field as it will be created, the owning account, the redirect destination and per-field errors with the received value. Nothing created, nothing fetched. |
| 3 | `POST …/apps/manifest/confirm` | re-validates, downloads logo, creates app + first key, redirects to `redirect_url?code=<code>&state=<state>`. Logo failure re-renders step 2 with HTTP status, content type and size (never body) and the choice "Create without logo". |

Manifest JSON:

```json
{ "name": "ReleaseDesk", "url": "https://releasedesk.example", "description": "…",
  "logo_url": "https://releasedesk.example/logo.png",
  "hook_attributes": { "url": "https://releasedesk.example/hook", "active": true },
  "redirect_url": "https://releasedesk.example/setup",
  "callback_urls": ["https://releasedesk.example/oauth/callback"],
  "public": true,
  "default_permissions": { "contents": "write", "releases": "write" },
  "default_events": ["push", "release"] }
```

Unknown top-level keys are reported as warnings, not errors. A webhook secret is generated when the manifest has none.

## Directory and install flow

| Route | Purpose | FR |
|---|---|---|
| `GET /explore/apps` | public apps, search by name, signed-in users only | FR-039 |
| `GET /-/apps/{slug}` | app page: logo, description, owner, homepage, permissions and events in plain language ("Read and write releases", "Receive push events"), Install button | FR-010 |
| `GET /-/apps/{slug}/installations/new` | pick account (accounts the user owns; for private apps only the app owner) | FR-009 |
| `GET/POST /-/apps/{slug}/installations/new/{account}` | permissions/events summary, *All repositories* / *Selected repositories* + repository picker; existing installation → redirect to its page; on success redirect to first callback URL `?installation_id=<id>&setup_action=install` | FR-010, FR-011, US2-6 |

## Installation management (owners of the installation account)

| Route | Purpose | FR |
|---|---|---|
| `GET /user/settings/installations`, `GET /org/{org}/settings/installations` | installed apps, pending permission updates, pending app requests (navbar shows count) | FR-012, FR-013, FR-035 |
| `GET …/installations/{id}` | permissions/events with **Updated** markers for pending changes, repository selection editor, Suspend/Unsuspend, Uninstall | FR-012, FR-035 |
| `POST …/installations/{id}/repositories` | change selection | FR-012 |
| `POST …/installations/{id}/accept` | accept pending permissions/events | FR-036 |
| `POST …/installations/{id}/suspend`, `…/unsuspend`, `…/delete` | | US4 |
| `POST …/installations/requests/{id}/dismiss` | dismiss an app request | FR-013 |

## Repository settings (repository admins)

| Route | Purpose | FR |
|---|---|---|
| `GET /{owner}/{repo}/settings/apps` | installations covering the repository (read-only for non-owners), "Request an app" search | FR-013 |
| `POST /{owner}/{repo}/settings/apps/request` | create request, email account owners | FR-013 |
| Branch protection allowlist user pickers | also offer `<slug>[bot]` of apps installed on the owner | FR-037 |

## Site administration

| Route | Purpose | FR |
|---|---|---|
| `GET /-/admin/apps` | all apps with owner, visibility, installation count, status | FR-014 |
| `POST /-/admin/apps/{id}/suspend`, `…/unsuspend` | instance-wide suspension | FR-014 |
| `GET /-/admin/users?type=bot` | bots listed with the existing Bot type filter | assumptions |

## User settings

`/user/settings/applications` → "Authorized OAuth2 applications" lists app authorizations with a "via app" label; Revoke ends user-to-server access immediately (FR-022).

## Content badge

Issues, comments, reviews, releases and commit views show the author plus a **via {App name}** label linking to `/-/apps/{slug}` when created with a user-to-server token (FR-024).

## Notifications and mail

- Email to owners of every installation account when an app raises/adds permissions or events (diff listed), when an app is switched to private, and on app requests.
- In-app: pending updates/requests count on the account's Installations navbar entry and a dashboard notice for owners (research R12).
