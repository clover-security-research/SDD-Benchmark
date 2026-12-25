# Data Model: Gitea Apps

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Models live in `models/app` and register themselves with `db.RegisterModel`. Timestamps are `timeutil.TimeStamp`. JSON columns use `xorm:"JSON TEXT"`. Migration IDs are the next free ones at planning time (370 to 372, package `modelmigration/v29`).

## New tables (migration 370)

### `app`

| Field | Type | Index | Notes |
|---|---|---|---|
| `id` | int64 | pk | the App ID |
| `owner_id` | int64 | index | user or organization that registered the app |
| `bot_user_id` | int64 | unique | `user` row of type bot, name `<slug>[bot]` |
| `slug` | string | unique | lower case, see rules |
| `name` | string | | 1 to 64 characters |
| `description` | text | | |
| `homepage_url` | string | | `http`/`https` |
| `visibility` | int | index | private, public |
| `permissions` | JSON | | declared permissions, category → level |
| `oauth2_application_id` | int64 | unique | client ID, hashed secret, callback addresses |
| `webhook_id` | int64 | unique | address, secret, on/off, subscribed events, last status |
| `is_suspended` | bool | | instance-wide, set by a site administrator |
| `suspended_unix` | timestamp | | |
| `created_unix`, `updated_unix` | timestamp | | |

Rules:
- Slug: `^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$`, at most 40 characters, not reserved (FR-005), unique.
- At most `[apps] MAX_APPS_PER_OWNER` rows per `owner_id` (FR-001); counted inside the creating transaction.
- `permissions["metadata"]` is always `read`. Levels are `read` or `write`; absent means none. `members` is at most `read`.
- Every subscribed event needs at least read in its category (FR-036).
- At least one callback address; all are `http`/`https`.
- The webhook secret is generated when not supplied (FR-008).

Relationships: one bot user, one `oauth2_application`, one `webhook`, up to two `app_key`, many `app_installation`.

### `app_key`

| Field | Type | Index | Notes |
|---|---|---|---|
| `id` | int64 | pk | |
| `app_id` | int64 | unique(`app_id`, `fingerprint`) | |
| `fingerprint` | string | unique(`app_id`, `fingerprint`) | `SHA256:` + base64 of the public key's SHA-256 |
| `public_key` | text | | PEM |
| `created_unix` | timestamp | | |
| `last_used_unix` | timestamp | | |

Rules: at most two per app, enforced in the creating transaction (FR-007). The private key is never written.

### `app_installation`

| Field | Type | Index | Notes |
|---|---|---|---|
| `id` | int64 | pk | the installation's identifier |
| `app_id` | int64 | unique(`app_id`, `account_id`) | |
| `account_id` | int64 | unique(`app_id`, `account_id`), index | user or organization |
| `repository_selection` | string | | `all` or `selected` |
| `permissions` | JSON | | permissions the owners approved |
| `update_notice` | JSON | | last change to show as **Updated**: changed categories with old and new level, events added and removed, time |
| `installer_id` | int64 | | |
| `is_suspended` | bool | | |
| `suspended_unix` | timestamp | | |
| `suspended_by_id` | int64 | | |
| `created_unix`, `updated_unix` | timestamp | | |

Rules:
- One installation per app and account (FR-012); a second attempt leads to the existing one.
- Created only by the account's owners, only for a public app or on the app owner's own account, and never while the app is suspended (FR-009, FR-010, FR-053).
- `permissions` is set to the app's declared permissions at installation and at **Accept**; it is lowered together with the app (research D13).

Derived values:
- effective permission per category = minimum of `app.permissions` and `app_installation.permissions` (FR-014);
- pending request = categories where the declared level is above the approved one;
- active = not suspended, and the app exists and is not suspended, and the feature is enabled.

### `app_installation_repo`

| Field | Type | Index | Notes |
|---|---|---|---|
| `id` | int64 | pk | |
| `installation_id` | int64 | unique(`installation_id`, `repo_id`) | |
| `repo_id` | int64 | unique(`installation_id`, `repo_id`), index | |

Rules: only for `selected` installations; the repository must be owned by the installation's account when added (FR-012). Rows are removed when the repository is deleted or transferred.

Coverage: an installation covers a repository when the repository's owner is the installation's account and the selection is `all` or a row exists.

### `app_installation_token`

| Field | Type | Index | Notes |
|---|---|---|---|
| `id` | int64 | pk | |
| `app_id` | int64 | index | |
| `installation_id` | int64 | index | |
| `token_hash` | string | unique | SHA-256 of the token |
| `permissions` | JSON | | fixed at issue |
| `repository_selection` | string | | `all` or `selected` |
| `repo_ids` | JSON (long text) | | for `selected` |
| `max_repo_id` | int64 | | for `all`: highest repository ID at issue |
| `created_unix` | timestamp | index | |
| `expires_unix` | timestamp | index | |

Rules:
- `permissions` ≤ effective permissions of the installation at issue; `repo_ids` ⊆ the installation's coverage at issue. A request beyond either is refused (FR-020).
- Narrowing an `all` installation by repositories produces a `selected` token.
- The token value exists only in the response that issued it (FR-019).

### `app_manifest_code`

| Field | Type | Index | Notes |
|---|---|---|---|
| `id` | int64 | pk | |
| `app_id` | int64 | index | |
| `code_hash` | string | unique | SHA-256 of the code |
| `credentials` | long text | | client secret, webhook secret and private key, encrypted with a key derived from the code |
| `expires_unix` | timestamp | index | creation + 10 minutes |

### `app_request`

| Field | Type | Index | Notes |
|---|---|---|---|
| `id` | int64 | pk | |
| `app_id` | int64 | unique(`app_id`, `repo_id`) | |
| `repo_id` | int64 | unique(`app_id`, `repo_id`) | |
| `account_id` | int64 | index | owner of the repository |
| `requester_id` | int64 | | |
| `created_unix` | timestamp | | |

Rules: one open request per app and repository (FR-015); owners are notified when the row is created. The row is removed when an installation of the app covers the repository, when an owner dismisses it, and with the app or repository.

## Changed tables

| Table | Change | Migration | Purpose |
|---|---|---|---|
| `issue`, `comment`, `release` | `via_app_id` int64, default 0 | 371 | "via <app>" badge (FR-035) |
| `notification` | `source_id` int64, default 0; two new `source` values | 372 | notifications about an installation or an app request (FR-015, FR-028) |

Column additions use `SyncWithOptions` with dropping disabled, as required for partial table migrations.

## Reused tables, no schema change

| Table | Use |
|---|---|
| `user` | the bot: `type = 4`, `name = <slug>[bot]`, `prohibit_login = true`, `max_repo_creation = 0`, avatar = logo |
| `oauth2_application` | `uid = bot user`; client ID, hashed secret, redirect URIs = callback addresses |
| `oauth2_grant`, `oauth2_authorization_code` | user authorization (FR-029 to FR-034) |
| `webhook` | `owner_id = bot user`, type `gitea`, JSON content type; `events` holds the subscriptions |
| `hook_task` | deliveries; the installation and repository are read from the stored payload |
| `protected_branch` | bot IDs in the existing allowlists |
| `audit_event` | new actions; `actor_credential` holds the app credential string |

## Types

### Permission categories and levels

`metadata`, `contents`, `issues`, `pull_requests`, `statuses`, `releases`, `packages`, `members`; levels `read`, `write`. Operations on a permission set: validate, minimum of two sets, "is within", difference (for pending requests and notices), derived token scope. Mapping in [contracts/permissions.md](contracts/permissions.md).

### Credential on the doer

| Kind | Fields | Encoded |
|---|---|---|
| assertion | app ID | `app-jwt:<app id>` |
| installation | token ID, derived scope | `app-installation:<token id>\|<scope>` |
| user | app ID, grant ID, derived scope | `app-user:<app id>:<grant id>\|<scope>` |

The scope in the encoding only feeds the existing scope checks; permissions are always read from the database.

## State transitions

```text
App            registered ──suspend (site admin)──▶ suspended ──unsuspend──▶ registered
               registered | suspended ──delete──▶ gone (bot deleted, content shows a deleted account)

Installation   (none) ──install (owner)──▶ active ──suspend──▶ suspended ──unsuspend──▶ active
               active | suspended ──uninstall | account deleted | app deleted──▶ gone
               on suspend: all of its installation tokens are deleted

Permissions    declared raised ──▶ pending on each installation ──accept (owner)──▶ approved = declared
               declared lowered ──▶ approved lowered on every installation at once

Token          issued ──expiry | revoke | suspend | uninstall──▶ gone

Manifest code  created with the app ──exchange | 10 minutes──▶ gone (credentials unrecoverable)

App request    open ──covering installation | dismiss | app or repository deleted──▶ gone
```

Events sent on transitions are listed in [contracts/webhook-events.md](contracts/webhook-events.md); audit actions in [research.md](research.md) D21.

## Cascades

| When | Then |
|---|---|
| app deleted | installations, selections, tokens, keys, manifest codes, requests, grants and client, webhook and deliveries, allowlist entries, logo; then the bot user |
| installation deleted | selections, tokens, allowlist entries of the bot in the account's repositories; `installation` *deleted* event |
| repository leaves the selection, is transferred or deleted | selection row, allowlist entries of the bot in that repository, requests for it; `installation_repositories` *removed* event (not when deleted with the account) |
| account deleted | its installations as above |
| owner account deletion | refused while it owns apps |
