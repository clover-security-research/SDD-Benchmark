# Data Model: Gitea Apps

All tables live in `models/apps` (package `apps`) unless noted. `*_unix` columns use `timeutil.TimeStamp`. Table creation is in migration `v370`. Foreign keys are by ID only, as elsewhere in Gitea.

## App (`app`)
| Field | Notes |
|-------|-------|
| id | PK, the **App ID** used as JWT `iss` |
| owner_id | user or organization, INDEX |
| name, slug | slug unique on the instance, immutable, derived from name (FR-002) |
| homepage_url, description, logo (avatar key) | logo stored locally, 256×256 |
| permissions | JSON `category → none/read/write` (metadata always read) |
| events | JSON list of subscribed event types |
| webhook_url, webhook_secret (encrypted), webhook_active | |
| callback_urls | JSON, mirrored to the linked OAuth2 application |
| is_public | visibility |
| bot_user_id | the `<slug>[bot]` user |
| oauth2_application_id | client ID and secret live there |
| suspended_unix, suspended_by, suspend_reason | instance-wide suspension |
| created_unix, updated_unix | |

Rules: name and slug unique, owner limited to `MAX_APPS_PER_OWNER`, user-owned apps need `ALLOW_USER_APPS` (org owners always allowed). Deleting the owner deletes the app.

## AppKey (`app_key`)
`id`, `app_id` INDEX, `fingerprint` unique (SHA-256 of the public key), `public_key`, `created_unix`, `last_used_unix`. At most 2 per app. Deleting a row takes effect on the next JWT.

## Installation (`app_installation`)
| Field | Notes |
|-------|-------|
| id, app_id INDEX, account_id INDEX | unique `(app_id, account_id)` |
| repository_selection | `all` or `selected` |
| permissions, events | JSON, the **granted** copy |
| pending_permissions, pending_events | JSON of increases awaiting owner approval |
| suspended_unix, suspended_by | |
| created_unix, updated_unix | |

State transitions: `active → suspended → active`, `active|suspended → uninstalled (row deleted)`. App edits: reductions are applied to granted values at once, increases go to `pending_*` until an account owner approves.

## InstallationRepository (`app_installation_repository`)
`id`, `installation_id`, `repo_id`, unique `(installation_id, repo_id)`. Only used when selection is `selected`. Removed when the repository is deleted or transferred out of the account. Renames need no change since IDs are used.

## InstallationToken (`app_installation_token`)
`id`, `installation_id` INDEX, `token_hash` unique, `token_last_eight`, `permissions` (JSON, computed at issue), `repo_ids` (JSON, empty = all repositories of the installation at request time), `expires_unix` INDEX, `created_unix`. Expired rows are removed by a cron task. Deleted on revoke, suspend or uninstall.

## UserAuthorization
Reuses `oauth2_grant` and the token machinery of the app's linked `OAuth2Application`. App-linked clients get 8 h access and 30 d refresh lifetimes. Users review and revoke them on the existing authorizations page.

## ManifestCode (`app_manifest_code`)
`id`, `code_hash` unique, `app_id`, `user_id`, `expires_unix` (10 minutes), deleted on exchange. The one-time payload (webhook secret, private key) is stored encrypted until exchanged.

## InstallationRequest (`app_installation_request`)
`id`, `app_id`, `account_id`, `repo_id`, `requested_by`, `created_unix`. Informational. Triggers a notification to the account's owners, grants nothing.

## Changes to existing tables
- `user`: bot users use `type = UserTypeBot`, plus a nullable `app_id` link so seat counts and sign-in checks exclude them.
- `hook_task`: `app_id`, `installation_id` (INDEX) for app deliveries.
- `issue`, `comment`, `release`, `review`: `via_app_id` (default 0) for the "via <app>" badge.
- Branch protection allowlists need no schema change, since they store user IDs.

## Derived
- **Effective token permission on a repository**: installation token → `token.permissions ∩ installation granted permissions`, only if the installation is active, the app is not suspended, and the repo is covered. User token → additionally `∩` the user's own permission (FR-022).
