# Phase 1 Data Model: Gitea Apps

New tables live in a new model package `models/app` (import alias `app_model`) and are created by one migration in `modelmigration/v29` (next free number: 370). Column names follow XORM's snake_case mapping. All timestamps are `timeutil.TimeStamp`.

Permissions are stored as a JSON object `{category: level}` with categories `metadata`, `contents`, `issues`, `pull_requests`, `statuses`, `releases`, `packages`, `organization_members` and levels `read` / `write`. Events are stored as a JSON array of webhook event names.

## New tables

### `app`

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | the App ID |
| `owner_id` | int64, index | user or organization that registered it |
| `bot_user_id` | int64, unique | the `<slug>[bot]` account |
| `oauth2_application_id` | int64, unique | client credentials (owned by the bot account) |
| `name` | string | display name |
| `slug` | string, unique | lower-case, immutable |
| `description` | text | plain text |
| `homepage_url` | text | `http`/`https` |
| `logo` | string | storage key of the 256×256 copy, empty when none |
| `webhook_url` | text | `http`/`https`, may be empty |
| `webhook_secret_encrypted` | text | encrypted with the instance secret key (needed to sign) |
| `webhook_active` | bool | |
| `callback_urls` | JSON text | registered callback addresses; first is the post-install redirect |
| `is_public` | bool | visibility |
| `permissions` | JSON text | requested permissions |
| `events` | JSON text | subscribed events |
| `suspended_unix` | timestamp | 0 = not suspended instance-wide |
| `suspended_by_id` | int64 | administrator |
| `created_unix`, `updated_unix` | timestamp | |

Rules:
- `slug` is derived from `name`, must satisfy the username rules, and must not equal an existing user/organization name or a reserved name (FR-003). Never updated.
- At most `[apps] MAX_APPS_PER_OWNER` rows per `owner_id`, checked inside the creating transaction (FR-005).
- `metadata` is always `read`; `organization_members` is at most `read` (FR-026).
- Every entry of `events` must be allowed by `permissions` (FR-036).
- `is_public` cannot change to false while an installation exists on an account other than `owner_id` (FR-052).
- Deleting an app deletes, in one transaction: installations and their repositories and tokens, keys, deliveries, manifest rows, the OAuth2 application with its grants, and the bot account (content it authored falls back to the ghost user as for any deleted account).
- An account that owns apps cannot be deleted (edge case "Owner account deletion").

### `app_key`

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `app_id` | int64, index | |
| `public_key` | text | PEM, RSA |
| `fingerprint` | string, index | SHA-256 of the public key |
| `created_unix` | timestamp | |
| `last_used_unix` | timestamp | |

Rules: at most two rows per app (FR-008); lookups always filter by `app_id` (FR-011).

### `app_installation`

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | installation identifier |
| `app_id` | int64, unique(`app_account`) | |
| `account_id` | int64, unique(`app_account`), index | user or organization installed on |
| `repo_selection` | string | `all` or `selected` |
| `permissions` | JSON text | approved by the owner |
| `events` | JSON text | approved by the owner |
| `installer_id` | int64 | who confirmed |
| `suspended_unix` | timestamp | 0 = active |
| `suspended_by_id` | int64 | |
| `created_unix`, `updated_unix` | timestamp | |

Rules:
- One row per (`app_id`, `account_id`) enforced by the unique index (FR-017).
- A private app can only be installed on `app.owner_id` (FR-014).
- Effective permissions = per-category minimum of `app.permissions` and `permissions`; effective events = intersection. *Pending changes* = what the app has beyond the installation; **Approve** overwrites both columns with the app's current values (FR-050).

State transitions:

```text
(none) --install--> active --suspend--> suspended --unsuspend--> active
active|suspended --uninstall--> (deleted, tokens deleted)
```

Suspension does not delete tokens; tokens issued before a suspension are deleted on unsuspend so they stay refused (Story 4, scenario 5).

### `app_installation_repo`

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `installation_id` | int64, unique(`inst_repo`) | |
| `repo_id` | int64, unique(`inst_repo`), index | |

Rules: only used with `repo_selection = selected`; the one function that writes this table verifies `repository.owner_id = installation.account_id` for every row (FR-016). Rows are removed when a repository is deleted or transferred to another owner.

### `app_installation_token`

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `installation_id` | int64, index | |
| `token_hash` | string, unique | SHA-256 of the token |
| `token_last_eight` | string | for display and audit |
| `permissions` | JSON text | empty = not narrowed |
| `repo_ids` | JSON text | empty = not narrowed |
| `expires_unix` | timestamp, index | |
| `created_unix` | timestamp | |

Rules: narrowing is validated against the installation at issue (FR-022) and re-intersected with present state on every use (FR-024), so a narrowed token never widens.

### `app_manifest`

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `uuid` | string, unique | identifier in the confirmation URL |
| `doer_id` | int64 | bound at first signed-in view, 0 before |
| `manifest` | text | JSON as received (≤ 64 KiB) |
| `state` | text | the sender's optional `state`, returned with the code (added in implementation) |
| `logo` | string | storage key of a fetched logo awaiting confirmation |
| `app_id` | int64 | set at confirmation |
| `code_hash` | string, index | SHA-256 of the one-time code, empty while pending |
| `secrets_encrypted` | text | ciphertext under a key derived from the code |
| `expires_unix` | timestamp, index | pending: 10 min after receipt; confirmed: 10 min after confirmation |
| `created_unix` | timestamp | |

State transitions:

```text
received --view (sign-in)--> bound --confirm--> confirmed --exchange--> (deleted)
any state --expiry--> (deleted with its unconfirmed logo)
```

### `app_delivery`

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `uuid` | string, unique | sent as the delivery header |
| `app_id` | int64, index | |
| `installation_id` | int64, index | kept after the installation is deleted |
| `repo_id` | int64 | 0 for lifecycle events |
| `event_type` | string | |
| `action` | string | the event's action, kept for the delivery list (added in implementation) |
| `is_pull` | bool | whether an `issue_comment` belongs to a pull request, needed to re-check the permission at send time (added in implementation) |
| `status_code` | int | HTTP status of the response, 0 if none (added in implementation) |
| `payload_content` | long text | the event payload |
| `outcome` | string | `pending`, `succeeded`, `failed`, `blocked`, `skipped` |
| `request_content`, `response_content` | long text | headers and response as for hook tasks; never the secret |
| `delivered_unix` | timestamp | |
| `created_unix` | timestamp, index | |

### `app_request`

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `app_id` | int64, unique(`app_account_requester`) | |
| `account_id` | int64, unique(`app_account_requester`), index | |
| `requester_id` | int64, unique(`app_account_requester`) | repository admin |
| `repo_id` | int64 | where the request was made |
| `created_unix` | timestamp | |

Removed when the app is installed on the account.

## Changes to existing tables

| Table | Change | Why |
|---|---|---|
| `notification` | add nullable `app_installation_id`; new source value `NotificationSourceAppInstallation` | in-app notices for permission changes and app requests (FR-020, FR-051) |
| `issue`, `comment`, `release`, `commit_status`, `review` | add nullable `via_app_id` | "via <app>" badge (FR-035) |

`user`, `oauth2_application`, `oauth2_grant` and `protected_branch` are reused unchanged:
- bot account = `user` row with `type = UserTypeBot`, name `<slug>[bot]`, no password, no e-mail login;
- client credentials = `oauth2_application` row with `uid = app.bot_user_id`, `redirect_uris = app.callback_urls`;
- user authorization = `oauth2_grant` row for that application; its `scope` is the fixed marker and is not used for access decisions.

## Non-persisted types

- **App doer** (`models/user/user_extdata.go`): `ExtDoerData` with kind (`installation` | `user`) and the credential ID; encodes as `app-installation:<id>` / `app-user:<id>`; `GetDoerPermissionUser` learns both prefixes. A third kind `jwt` (`app-jwt:<app id>`, added in implementation) marks a request authenticated with the app credential; it is accepted on the `/app` endpoints only and resolves to no repository or account access.
- **Effective grant** (`models/perm/access`): result of resolving an app doer against a repository or account: covered flag, per-category level, app ID. Attached to `Permission` so routes for categories without a repository unit (statuses) can ask it.

## Entity relationships

```text
user/org (owner) 1 ── n app 1 ── 1 user (bot)
                         │ 1 ── 1 oauth2_application 1 ── n oauth2_grant n ── 1 user
                         │ 1 ── 0..2 app_key
                         │ 1 ── n app_delivery
                         └ 1 ── n app_installation n ── 1 user/org (account)
                                    │ 1 ── n app_installation_repo n ── 1 repository
                                    └ 1 ── n app_installation_token
```
