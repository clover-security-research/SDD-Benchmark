# Data Model: Gitea Apps

**Feature**: `001-gitea-apps` | **Spec**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

All tables are new unless stated, live in `models/app`, and are created by one migration (ID 370, `modelmigration/v29`). Timestamps are `timeutil.TimeStamp`. `models/app` stores foreign keys as plain IDs and imports no other model package except `models/db`, `models/perm` and `models/unit` (research D1).

## Value types

### PermissionSet

JSON object, one entry per category; missing means `none`.

| Key | Allowed values |
|---|---|
| `metadata` | `read` (always present) |
| `contents`, `issues`, `pull_requests`, `statuses`, `releases`, `packages` | `none`, `read`, `write` |
| `members` | `none`, `read` |

Operations (pure functions, unit tested): `Min(a, b)`, `Exceeds(a, b)` (any category of `a` above `b`), `Diff(old, new)` (raised / lowered categories), `ToUnitModes()` (research D6), `ToTokenScope()` (research D5).

### EventSet

JSON array out of: `push`, `create`, `delete`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `release`, `status`, `repository`, `member`. Each event has a required category (research D11); an event whose category is `none` in the same record is invalid.

## Entities

### App (`app`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | the App ID used as assertion issuer |
| `owner_id` | int64, index | user or organization |
| `name` | string | display name, editable |
| `slug` | string, unique | derived at creation, immutable |
| `bot_user_id` | int64, unique | the `<slug>[bot]` user |
| `oauth2_application_id` | int64, unique | client ID / secret / callback addresses live there |
| `homepage_url`, `description` | string / text | |
| `is_public` | bool, index | visibility |
| `permissions` | json PermissionSet | currently requested |
| `events` | json EventSet | currently subscribed |
| `webhook_url` | text | http/https |
| `webhook_secret_encrypted` | text | never returned or rendered |
| `webhook_active` | bool | |
| `suspended_unix` | timestamp, 0 = not suspended | instance-wide, set by site administrators |
| `created_unix`, `updated_unix` | | |

Rules: at most `[apps] MAX_APPS_PER_OWNER` per `owner_id`; a user owner requires `[apps] ALLOW_USER_APPS`; only the owner user or owners of the owning organization manage it; at least one callback address; events must be readable under `permissions`. The logo is the bot user's avatar.

### Bot account (existing `user` table)

A row with `type = bot`, `name = <slug>[bot]`, no password, `max_repo_creation = 0`. No schema change. Created and deleted only together with its app.

### AppKey (`app_key`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `app_id` | int64, index | |
| `public_key` | text | PEM |
| `fingerprint` | string, unique | SHA-256 |
| `created_unix`, `last_used_unix` | | |

Rules: at most two rows per app; the private half is never stored here. Deleting the row invalidates assertions signed with it at once.

### Installation (`app_installation`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `app_id` | int64 | unique together with `account_id` |
| `account_id` | int64, index | user or organization installed on |
| `repository_selection` | `all` / `selected` | |
| `permissions` | json PermissionSet | approved by the account's owners |
| `events` | json EventSet | approved |
| `installed_by_id` | int64 | informational; the installation belongs to the account |
| `suspended_unix`, `suspended_by_id` | | 0 = active |
| `tokens_issued` | int64 | cumulative counter for statistics |
| `created_unix`, `updated_unix` | | |

Derived: *effective permissions* = `Min(app.permissions, installation.permissions)`; *effective events* = intersection; *pending changes* = categories and events where the app exceeds the installation.

State transitions:

```text
(none) --install--> active --suspend--> suspended --unsuspend--> active
active | suspended --uninstall / app deleted / account deleted--> (removed)
active --accept changes--> active (permissions, events := app's current)
any --app lowers a permission or drops an event--> same state, approved values lowered
```

Only owners of `account_id` perform install, selection changes, accept, suspend, unsuspend and uninstall.

### Selected repository (`app_installation_repo`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `installation_id` | int64 | unique together with `repo_id` |
| `repo_id` | int64, index | must belong to the installation's account |

Used only when `repository_selection = selected`. Rows are removed when the repository is deleted or transferred. Coverage always also requires `repository.owner_id = installation.account_id`.

### Installation token (`app_installation_token`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `installation_id`, `app_id` | int64, index | |
| `token_hash` | string, unique | salted SHA-256 |
| `token_salt`, `token_last_eight` | string | `token_last_eight` indexed |
| `permissions` | json PermissionSet | never above the effective permissions at issue time |
| `repo_ids` | json []int64 | empty = every repository of the installation |
| `expires_unix` | timestamp, index | ≤ `[apps] INSTALLATION_TOKEN_LIFETIME` ≤ 1 h |
| `created_unix` | | |

Rules: refused at issue time if the installation or app is suspended, if a named repository is missing or outside the selection, or if a requested permission exceeds the effective one (whole request fails). Access at use time is recomputed from current installation and app state. Deleted by the app (revoke), with the installation, or by cron after expiry.

### User authorization (existing `oauth2_grant`)

The grant between a user and the app's `OAuth2Application`. No schema change. The user-acting token and refresh credential are the OAuth2 JWTs issued for it with app-specific lifetimes (research D7). Deleting the grant revokes immediately.

### Manifest (`app_manifest`)

| Field | Type | Notes |
|---|---|---|
| `id` | string pk | unguessable; used in the confirmation URL |
| `owner_name` | string | empty = the confirming user's own account |
| `user_id` | int64 | 0 until first viewed by a signed-in user |
| `manifest` | text | as received, at most `64 * 1024` bytes |
| `state` | string | passed back to the redirect address |
| `logo_key`, `logo_error` | string | cached result of the single logo fetch |
| `app_id` | int64 | set on confirmation |
| `code_hash` | string, unique | SHA-256 of the one-time code, set on confirmation |
| `secrets_encrypted` | text | private key, client secret, webhook secret; set on confirmation |
| `expires_unix` | timestamp, index | ten minutes from submission, reset to ten minutes on confirmation |

State transitions: `submitted → viewed (bound to user) → confirmed (app created, code issued) → exchanged (row deleted)`; any state `→ expired (row and stored secrets deleted by cron)`.

### Delivery (`app_delivery`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `uuid` | string, unique | delivery header value |
| `app_id` | int64, index | |
| `installation_id` | int64 | kept after uninstall for history |
| `event_type` | string | |
| `payload_content` | longtext | |
| `is_delivered`, `is_succeed` | bool | |
| `delivered` | nanosecond timestamp | |
| `request_content`, `response_content` | longtext | as `hook_task`, visible only to the app owner |

Redelivery creates a new row copying payload and event. Old rows are removed by the hook-task cleanup cron.

### App request (`app_request`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `app_id` | int64 | unique together with `account_id`, `repo_id` |
| `account_id`, `repo_id` | int64 | |
| `requester_id` | int64 | a repository admin |
| `created_unix` | | |

Grants nothing; removed when the app is installed on the account or deleted.

### App notice (`app_notice`) and `notification.app_notice_id` (new column)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `kind` | `permissions_changed` / `app_requested` / `app_deleted` | |
| `app_id`, `app_name` | | name snapshot |
| `account_id`, `installation_id` | int64 | link target |
| `details` | json | changed categories / events, requesting repository |
| `created_unix` | | |

`notification` gains source `NotificationSourceApp` and nullable `app_notice_id`; such rows have `repo_id = 0` and `issue_id = 0`.

### Attribution (`app_attribution`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `type` | `issue` / `comment` / `release` / `review` / `commit` | unique together with `object_id`, `repo_id`, `commit_sha` |
| `object_id` | int64 | 0 for commits |
| `repo_id`, `commit_sha` | | for commits |
| `app_id`, `app_slug`, `app_name` | | snapshot survives app deletion |

## Relationships

```text
user/org (owner) 1 ── n App 1 ── 1 bot user
                         │  1 ── 1 OAuth2Application 1 ── n OAuth2Grant (user authorization)
                         │  1 ── 0..2 AppKey
                         │  1 ── n Delivery
                         └─ 1 ── n Installation n ── 1 user/org (account)
                                    │ 1 ── n Selected repository n ── 1 repository
                                    └ 1 ── n Installation token
```

## Deletion rules

| Deleted | Effect |
|---|---|
| App | installations, selections, tokens, keys, deliveries, requests, its OAuth2 application with grants and codes, pending manifests, then the bot user (content remains, shown as for a deleted account); accounts with installations are notified |
| Installation | its selections and tokens; `installation.deleted` sent |
| Account owning apps | refused until its apps are deleted |
| Account with installations | installations removed, apps told |
| Repository (deleted or transferred) | removed from selections; `installation_repositories.removed` sent |
| User with authorizations | grants removed by the existing OAuth2 cleanup |

## Audit actions (added to `models/audit/action.go`)

`{user|organization}:app:{create,update,delete,key:add,key:remove,secret:regenerate,manifest:convert}`, `system:app:{suspend,unsuspend}`, `{user|organization}:app_installation:{create,delete,suspend,unsuspend,repositories:update,permissions:accept,token:issue}`. Metadata carries names, IDs, changed field names, repository counts and permission maps; never secrets.
