# Data Model: Gitea Apps

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Table names follow the XORM defaults for `models/app` structs. Every table has `created_unix` and `updated_unix` unless noted. Owner-scoped queries use indexes on the owner or installation column.

## App (`app`)

| Field | Notes |
|-------|-------|
| `id` | Primary key; shown as the App ID |
| `slug` | Unique on the instance; lowercase alphanumeric and `-`, no leading or trailing `-`; also reserves `<slug>-bot` (R-01) |
| `name`, `description`, `homepage_url`, `logo_storage_path` | Editable by the owner (FR-005) |
| `owner_id` | A user or an organization (`user.id`) |
| `bot_user_id` | The `UserTypeBot` account, login `<slug>-bot`; `0` while not created |
| `client_id`, `client_secret_hash` | OAuth2 client credentials; secret stored hashed like existing OAuth2 apps |
| `webhook_secret` | Encrypted at rest, used for HMAC-SHA256 signing (FR-029) |
| `callback_urls` | Used by the authorization-code flow (FR-022) |
| `permissions` | Set of `AccessTokenScopeCategory` values (R-04) |
| `events` | Set of subscribed hook event types (FR-027) |
| `visibility` | `public` or `private` (FR-015) |
| `suspended_unix` | Instance-wide suspension by a site administrator (FR-020); `0` when active |
| `deleted_unix` | Soft-delete marker; deletion removes keys, installations and tokens (spec Assumptions) |

**Validation**: name and description length limits from existing repository field limits; `homepage_url`, callback URLs and `redirect_url` must be absolute `https`/`http` URLs (manifest edge case); owner must be the signed-in user or an organization owner; an owner has at most `MAX_APPS_PER_OWNER` apps (FR-002).

## App key (`app_key`)

| Field | Notes |
|-------|-------|
| `id` | |
| `app_id` | Indexed |
| `fingerprint` | `SHA256:` + base64 of the DER public key, unique per app (FR-004) |
| `public_key_pem` | PKIX PEM; the private key is never stored |
| `last_used_unix` | Updated on successful JWT verification |
| `deleted_unix` | Deleting a key takes effect immediately (FR-004) |

**Validation**: at most two non-deleted keys per app (FR-004). The count and insert run in one transaction, and the check is repeated in a conditional insert so that two concurrent requests cannot create three keys.

## Bot account

Not a separate table. It is a `user` row with `type = UserTypeBot`, `name = <slug>-bot`, and `prohibit_login = true`. It uses no seat (FR-003). Its display name is `<slug>[bot]`.

## Installation (`app_installation`)

| Field | Notes |
|-------|-------|
| `id` | |
| `app_id` | Indexed with `account_id` (unique pair) |
| `account_id` | The user or organization the app is installed on |
| `installed_by_user_id` | The owner who installed it (FR-016) |
| `repository_selection` | `all` or `selected` (FR-017) |
| `permissions_snapshot` | Permissions the installation was approved with; compared with the app's current permissions to drive the **Updated** marking (FR-042) |
| `events_snapshot` | Same for subscribed events |
| `updated_marker_unix` | Set when the app's permissions or events change; cleared when the installation owner views the page (FR-042) |
| `suspended_unix`, `suspended_by_user_id` | Suspension state (FR-021) |
| `deleted_unix` | Uninstall marker; the row is kept for audit, and tokens for it are deleted |

**State transitions**:

```text
created --suspend--> suspended --unsuspend--> active
active / suspended --uninstall--> deleted
active --app becomes private and account is not the owner's--> suspended (system reason)
any --app suspended by site admin--> blocked (app suspension, checked separately)
```

**Validation**: only owners of `account_id` may create, change the selection of, suspend, unsuspend or uninstall (FR-018). A private app may only be installed on the app owner's own account (FR-015).

## Installation repository (`app_installation_repository`)

| Field | Notes |
|-------|-------|
| `installation_id`, `repo_id` | Unique pair; present only for `repository_selection = selected` |

**Validation**: a repository is removed from the selection when it is deleted or moves to another account, and the owner is notified (spec edge case). A repository created later is not added to `selected` installations (spec edge case).

## Installation token (`app_installation_token`)

| Field | Notes |
|-------|-------|
| `id` | |
| `installation_id` | Indexed |
| `token_hash` | SHA-256 of the token, unique (R-03) |
| `scope` | Computed `AccessTokenScope` at issue time (FR-009) |
| `repo_ids` | Narrowed repository IDs (FR-010); JSON list, empty means the installation's whole selection |
| `expires_unix` | `created + min(INSTALLATION_TOKEN_LIFETIME, 1h)` (FR-011) |
| `last_used_unix` | Updated on use, like personal access tokens |

**Validation**: a narrowed `repo_ids` must be a subset of the installation's repositories, and the requested permissions must be a subset of the computed ones (FR-010). Either violation returns an error and creates no row.

## User authorization (`app_user_authorization`)

Backs user-to-server tokens (FR-022 to FR-026). It is a row for the OAuth2 grant of the app's OAuth2 client, reusing the existing grant model in `models/auth/oauth2.go`. Revocation deletes the grant and its tokens. No new table is needed if the grant model covers the fields; **verify at implementation** (R-09).

## Manifest code (`app_manifest_code`)

| Field | Notes |
|-------|-------|
| `id` | |
| `code_hash` | SHA-256 of the one-time code, unique |
| `app_id` | Created with the app |
| `expires_unix` | `now + 600` (FR-034) |
| `used_unix` | `0` until exchanged; set by the conditional update (R-06) |

**State transitions**: `issued --exchange within 10 min--> used`; `issued --time passes--> expired`. Expired and used codes are refused (spec User Story 6).

## Delivery (existing `hook_task`)

Reused as-is (R-05). One row per (app webhook, installation, event). Its payload includes the `installation` object (see [contracts/webhook.md](contracts/webhook.md)). Redelivery uses the existing replay path.

## Changed existing struct: `webhook`

| Field | Change |
|-------|--------|
| `app_id` | New, `BIGINT`, default `0`, indexed. Migration `modelmigration/v29/v370.go`. Rows with `app_id > 0` are excluded from system, default and repository hook lists. |

## Audit entries

New actions in `models/audit/action.go` (FR-043), each with an actor, a scope and the changed fields where relevant:

- `app:create`, `app:update`, `app:delete`
- `app:key:create`, `app:key:delete`
- `app:installation:create`, `app:installation:delete`, `app:installation:suspend`, `app:installation:unsuspend`, `app:installation:repository_selection`
- `app:installation:token:create` (records installation, repository count and permissions, FR-043)
- `app:suspend`, `app:unsuspend` (site administrator, instance-wide)

## Credential kind (not persisted)

A new `ExtDoerData` kind (R-11) records that a request used a user-to-server token of a given app. It is used to render the "via app" badge (FR-025).
