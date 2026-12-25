# Contract: Web pages and routes

All routes exist only while `[apps] ENABLED = true`; otherwise they are not found and the navigation entries are hidden. POST routes are same-origin protected like every form on the instance unless noted. "Owner" of an organization means a member of its owner team; a site administrator passes the organization owner check as elsewhere.

## App owner (developer)

`{settings}` is `/user/settings` or `/org/{org}/settings`. Organization routes require an organization owner; non-owners get "not found" (US1 scenario 2). The user routes for creating an app require `[apps] ALLOW_USER_REGISTRATION = true`; existing apps stay manageable when it is off.

| Method and path | Purpose |
|---|---|
| `GET {settings}/apps` | list of the account's apps, link to the installed apps |
| `GET {settings}/apps/new` | registration form; with `manifest` the confirmation page ([manifest.md](manifest.md)) |
| `POST {settings}/apps/new` | from any origin: manifest redirect only. Same origin: create the app |
| `GET {settings}/apps/{slug}` | edit form: name, homepage, description, logo (upload or address), visibility, permissions, events, webhook address and on/off, callback addresses; App ID and client ID |
| `POST {settings}/apps/{slug}` | save; shows what installations will be asked to accept |
| `POST {settings}/apps/{slug}/client_secret` | regenerate; shown once |
| `POST {settings}/apps/{slug}/webhook_secret` | regenerate; shown once |
| `POST {settings}/apps/{slug}/keys` | generate a key; answers with the private key as a `.pem` download |
| `POST {settings}/apps/{slug}/keys/{id}/delete` | delete a key |
| `GET {settings}/apps/{slug}/deliveries` | recent deliveries |
| `POST {settings}/apps/{slug}/deliveries/{uuid}/redeliver` | redeliver |
| `GET {settings}/apps/{slug}/installations` | accounts the app is installed on, with count |
| `POST {settings}/apps/{slug}/delete` | delete the app; confirmation by typing the name |

After registration the page shows the App ID, client ID and client secret once.

## Directory and installation

| Method and path | Who | Purpose |
|---|---|---|
| `GET /explore/apps` | as other explore pages | App directory: public, non-suspended apps with logo, name, description, owner; search by name |
| `GET /-/apps/{slug}` | public app: as explore pages. Private app: only its owner; others get "not found" | app page with description, permissions, events, **Install** / **Configure** |
| `GET /-/apps/{slug}/install` | signed in | choose the account (only accounts the user may install on), review permissions and events, choose *All* or *Selected repositories*. `?target_id=` and `?repository_ids=` preselect |
| `POST /-/apps/{slug}/install` | owner of the chosen account | create the installation, then redirect to the app's first callback address with `installation_id` and `setup_action=install`, nothing else. An existing installation redirects to its page instead |

Refused with "not found": installing a private app on another account, installing on an account the user does not own, repositories that do not belong to the account, a suspended app.

## Installations of an account

| Method and path | Purpose |
|---|---|
| `GET {settings}/installations` | installed apps, open app requests from repository admins |
| `GET {settings}/installations/{id}` | permissions (changed lines marked **Updated**, pending request with **Accept**), events, repository selection, who installed it, state |
| `POST {settings}/installations/{id}/repositories` | change the selection |
| `POST {settings}/installations/{id}/accept` | accept the pending permissions |
| `POST {settings}/installations/{id}/dismiss` | clear the **Updated** marks |
| `POST {settings}/installations/{id}/suspend`, `/unsuspend` | |
| `POST {settings}/installations/{id}/delete` | uninstall |
| `POST {settings}/installations/requests/{id}/dismiss` | dismiss an app request |

## Repository

| Method and path | Who | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/settings/apps` | repository admin | installations covering this repository with their permissions; search for a public app to request |
| `POST /{owner}/{repo}/settings/apps/request` | repository admin | request an app; owners are notified once per open request |
| branch protection form | repository admin | the user pickers of the push, force-push, delete, merge and bypass allowlists also offer the bots of apps whose installation covers the repository |

## User

| Where | Change |
|---|---|
| `/user/settings/applications`, authorized applications | apps the user authorized appear with their logo and "acts on your behalf where installed"; **Revoke** invalidates access and refresh tokens |
| `/login/oauth/authorize` consent page | for an app's client: "<App> wants to act on your behalf" with the explanation that it can only do so in repositories where the app is installed and never more than the user |
| issue, pull request, comment and release views | "via <app>" badge next to the author for content created with a user token |
| notifications | entries for permission changes of an installation and for app requests, linking to the installation page |

## Site administration

| Method and path | Purpose |
|---|---|
| `GET /-/admin/apps` | all apps with owner, visibility, installation count, state; counts of apps, active installations, tokens issued in the last hour, delivery success rate |
| `POST /-/admin/apps/{id}/suspend`, `/unsuspend` | instance-wide suspension |
| existing user list | bots of apps are listed with the bot type; they cannot be edited, deleted or given tokens there |

## Git, LFS, packages

No new routes. Existing Git HTTP, LFS and package registry routes accept installation tokens and user tokens as the password (or bearer token where the protocol uses one). The user name is ignored for installation tokens; `x-access-token` is the documented value.
