# Contract: Web routes and pages

Server-rendered Go templates with Fomantic forms; no new Vue component is required. Repository picking reuses the existing repository search dropdown. All pages 404 when `[apps] ENABLED=false`.

| Route | Who | Purpose | Spec |
|---|---|---|---|
| `/user/settings/apps`, `/org/{org}/settings/apps` | user / org owners | list registered apps, **New app** (hidden for users when `ALLOW_USER_APPS=false`) | US1, FR-001 |
| `.../settings/apps/new` (GET/POST) | same | registration form: name, homepage, description, logo upload or address, webhook URL/secret/active, callback addresses, permissions matrix, events, visibility | US1 |
| `.../settings/apps/{slug}` | app owners | General: App ID, client ID, secret regenerate, edit fields, logo | FR-004, FR-008 |
| `.../settings/apps/{slug}/keys` | app owners | generate (downloads PEM once), list fingerprints, delete; generate disabled at 2 keys with message | FR-006 |
| `.../settings/apps/{slug}/advanced` | app owners | recent deliveries (reuses `repo/settings/webhook/history.tmpl`), redeliver, delete app (danger zone) | FR-036 |
| `.../settings/apps/manifest`, `.../manifest/{uuid}` | see contracts/manifest.md | | US7 |
| `/explore/apps` | anyone | directory of public apps | US2 |
| `/apps/{slug}` | anyone who can see it | app page, **Install** button; install count only for owner and site admins | US2 |
| `/apps/{slug}/installations/new` (GET/POST) | signed-in | pick account (user or owned orgs; non-installable accounts disabled with reason), plain-language permissions/events, *All* / *Selected* repositories; existing installation → redirect to it | FR-012–FR-015 |
| `/user/settings/installations`, `/org/{org}/settings/installations` | account owners | installed apps | FR-016 |
| `.../settings/installations/{id}` | account owners | permissions/events with **Updated** marks and **Accept**, repository selection, suspend/unsuspend, uninstall, pending requests | FR-016, FR-030 |
| `/{owner}/{repo}/settings/apps` | repo admins | installations covering the repository; **Request app** (search public apps or owner's apps) | FR-017 |
| `/{owner}/{repo}/settings/branches/edit` | repo admins | push/merge/bypass user pickers also offer bots of installations covering the repo | FR-042 |
| `/admin/apps` | site admins | all apps, installation counts, metrics (tokens/hour, delivery success), suspend/unsuspend | FR-018, FR-046 |
| `/user/settings/applications` | user | authorized apps appear in the existing OAuth2 grants list with app name/logo, **Revoke** | FR-028 |
| `/login/oauth/authorize` | user | consent screen variant: "<app> by <owner> wants to act on your behalf" | FR-026 |

Badges: issue/comment/review/release headers render `via <app name>` linking to `/apps/{slug}` when `ViaAppID` is set. Bot users render with the existing bot label.

Locale strings are added only to `options/locale/locale_en-US.json` under `apps.*`, `settings.apps.*`, `admin.apps.*`. New mail templates: `templates/mail/user/app_permissions_changed.tmpl`, `templates/mail/user/app_installation_requested.tmpl`.
