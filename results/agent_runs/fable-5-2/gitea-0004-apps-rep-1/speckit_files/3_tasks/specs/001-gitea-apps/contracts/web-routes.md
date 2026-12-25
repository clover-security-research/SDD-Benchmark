# Contract: Web interface

Pages are Go templates under `templates/`, handlers under `routers/web/`. State-changing routes keep the default cross-origin protection unless stated. Every app-supplied value is rendered as text (Go template auto-escaping, no `SafeHTML`, no Markdown). Logos are served only from Gitea's own storage. With `[apps] ENABLED = false` all routes answer `404`.

## App directory and install

| Method | Path | Access | Behaviour |
|---|---|---|---|
| GET | `/-/apps` | signed-in | directory of public apps |
| GET | `/-/apps/{slug}` | anyone for public apps; managers for private ones, else `404` | app page with **Install** |
| GET | `/-/apps/{slug}/install` | signed-in | account picker: own account and organizations the user owns; private app: owner account only |
| GET | `/-/apps/{slug}/install/{account}` | owner of `{account}` | permissions and events in plain language, repository choice; already installed → redirect to the installation page |
| POST | `/-/apps/{slug}/install/{account}` | owner of `{account}` | creates the installation; redirects to the app's first registered callback address with `installation_id` and `setup_action=install` (or to the installation page when the app has none) |

## Installations (user and organization settings)

Base: `/user/settings/installations` and `/org/{org}/settings/installations`.

| Method | Path | Behaviour |
|---|---|---|
| GET | `` | list |
| GET | `/{id}` | details: permissions, events, lines marked **Updated** when the app asks for more, repository selection |
| POST | `/{id}/repositories` | change selection (`all` / `selected` + repository IDs owned by the account) |
| POST | `/{id}/approve` | approve the app's added permissions and events |
| POST | `/{id}/suspend` · `/{id}/unsuspend` | |
| POST | `/{id}/uninstall` | |

Organization routes require ownership (the existing organization settings guard); an `{id}` of another account → `404`.

## App registration (developer settings)

Base: `/user/settings/apps` and `/org/{org}/settings/apps` (organization owners only).

| Method | Path | Behaviour |
|---|---|---|
| GET | `` | list; **New app** hidden for user accounts when `ALLOW_USER_APPS = false` |
| GET, POST | `/new` | register; errors shown next to the field (slug conflict next to the name) |
| GET, POST | `/{slug}` | edit details, permissions, events, webhook, visibility; slug read-only |
| POST | `/{slug}/logo` | upload or fetch-by-address; failure shows one of: not permitted, unreachable, HTTP status, not an image, too large, timed out |
| POST | `/{slug}/keys` | generate key; response is the PEM download (once) |
| POST | `/{slug}/keys/{id}/delete` | |
| POST | `/{slug}/client-secret` · `/{slug}/webhook-secret` | regenerate; shown once |
| GET | `/{slug}/deliveries` | recent deliveries with outcome |
| POST | `/{slug}/deliveries/{uuid}/redeliver` | |
| POST | `/{slug}/delete` | |

## Manifest

| Method | Path | Access | Behaviour |
|---|---|---|---|
| POST | `/-/apps/manifest` | any origin, no sign-in | form field `manifest` (JSON, ≤ 64 KiB), optional `state`; stores it and answers `303` to the next row; nothing else happens |
| GET | `/-/apps/manifest/{uuid}` | signed-in | confirmation page: every value, owning account picker, return address, fetched logo or the reason it failed; problems shown next to the field with the received value; **Create app** disabled when any problem exists |
| POST | `/-/apps/manifest/{uuid}` | signed-in, same user, same-origin | creates the app; redirects to `redirect_url?code=…&state=…` |

Manifest fields: `name`, `url`, `description`, `logo_url`, `hook_attributes {url, active}`, `redirect_url`, `callback_urls`, `public`, `default_permissions`, `default_events`.

## Repository settings

| Method | Path | Access | Behaviour |
|---|---|---|---|
| GET | `/{owner}/{repo}/settings/apps` | repository admins | installations covering the repository with their permissions; **Request an app** |
| POST | `/{owner}/{repo}/settings/apps/request` | repository admins | notifies the account's owners with a link to the install screen |

Branch protection user pickers offer bot accounts of apps covering the repository.

## Authorizing an app (existing OAuth2 pages)

`/login/oauth/authorize`, `/login/oauth/access_token`: for an app's client the consent page reads "<App> by <owner> wants to act on your behalf", lists nothing as selectable, and ignores the `scope` parameter. Authorized apps appear in **Settings → Applications** with **Revoke**.

## Site administration

| Method | Path | Behaviour |
|---|---|---|
| GET | `/-/admin/apps` | all apps: owner, visibility, installation count, suspension |
| POST | `/-/admin/apps/{slug}/suspend` · `/unsuspend` | |

Admin user pages show app bot accounts read-only.

## Authorship

Content created with a user-to-server token shows a **via <app>** label next to the author.
