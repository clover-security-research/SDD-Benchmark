# Data Model: Gitea Apps

Phase 1 output for [plan.md](plan.md). All tables are XORM structs in `models/app` unless noted, created by migration `modelmigration/v29/v370.go` (id 370). Every list query orders by `id` as tiebreaker. Timestamps are `timeutil.TimeStamp`.

## Shared value types

### `Permissions` (JSON TEXT)

Map of category → level, stored as JSON object, e.g. `{"contents":"write","issues":"read","metadata":"read"}`.

- Categories: `metadata`, `contents`, `issues`, `pull_requests`, `commit_statuses`, `releases`, `packages`, `organization_members`.
- Levels: `none` < `read` < `write`. Missing key = `none`.
- Validation: unknown category or level → error; `metadata` is always forced to `read`; `organization_members` may not be `write`.
- Operations: `Min(a, b)` per category, `LessOrEqual(a, b)`, `Raised(old, new) []category`, `ToAccessTokenScope()` (see [research.md R7](research.md#r7-permission-categories--existing-scopes-and-units)), `UnitMode(unit.Type)`.

### `Events` (JSON TEXT)

Sorted list of subscribable event names: `push`, `create`, `delete`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `release`, `status`, `repository`, `member`. Each maps to the existing `webhook_module.HookEventType` set(s) it covers and to a required read category (research R11). Validation: unknown event → error; event whose required category is `none` in the app's permissions → error "event X needs Y: read".

## Entities

### App (`app`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 pk | App ID shown to users and used as JWT `iss` |
| `owner_id` | int64, INDEX | user or organization; `COUNT(*) WHERE owner_id=?` ≤ `MAX_APPS_PER_OWNER` |
| `name` | VARCHAR(255) | required, 1–34 chars after trim |
| `lower_name` | VARCHAR(255) UNIQUE | instance-unique, case-insensitive |
| `slug` | VARCHAR(34) | derived from name (research R3) |
| `lower_slug` | VARCHAR(34) UNIQUE | |
| `description` | TEXT | ≤ 2048 chars, markdown not rendered |
| `homepage_url` | TEXT | required, `http(s)` |
| `bot_user_id` | int64 UNIQUE | `user.id` of `<slug>[bot]` |
| `oauth2_application_id` | int64 UNIQUE | linked `oauth2_application` (client ID/secret, callback URLs) |
| `permissions` | Permissions | current requested set |
| `events` | Events | current subscribed set |
| `webhook_secret_encrypted` | TEXT | `secret.EncryptSecret(setting.SecretKey, …)`; may be empty |
| `is_public` | bool NOT NULL DEFAULT false | private = installable only on owner |
| `is_suspended` | bool NOT NULL DEFAULT false | instance-wide, site admin only |
| `suspended_by` | int64 | admin user id |
| `suspended_unix` | TimeStamp | |
| `created_unix` / `updated_unix` | TimeStamp created/updated | |

- Webhook URL and active flag live on the linked `webhook` row (`webhook.app_id = app.id`, exactly one per app). Callback URLs live on the linked OAuth2 application's `redirect_uris` (1..10, `http(s)` or loopback).
- Relationships: 1 owner (`user`), 1 bot (`user`), 1 OAuth2 application, 1 webhook, 0..2 keys, 0..n installations.
- Lifecycle: created → (edited)* → [suspended ⇄ active] → deleted (bot deactivated, all children removed; research R20).

### AppKey (`app_key`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `app_id` | int64, INDEX, UNIQUE(app_fp) | |
| `fingerprint` | VARCHAR(64), UNIQUE(app_fp) | `SHA256:<base64>`; used as JWT `kid` |
| `public_key` | TEXT | PKIX PEM |
| `created_unix` | TimeStamp created | |
| `last_used_unix` | TimeStamp | updated at most once a minute |

- ≤ 2 rows per `app_id`. Private key never stored (except encrypted, transiently, in `app_manifest_code`).

### Installation (`app_installation`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 pk | installation ID |
| `app_id` | int64, UNIQUE(app_account), INDEX | |
| `account_id` | int64, UNIQUE(app_account), INDEX | user or organization |
| `repository_selection` | SMALLINT | `1 = all`, `2 = selected` |
| `permissions` | Permissions | accepted set |
| `events` | Events | accepted set |
| `pending_update` | bool NOT NULL DEFAULT false | app raised/added something not yet accepted |
| `installer_id` | int64 | user who installed |
| `is_suspended` | bool NOT NULL DEFAULT false | |
| `suspended_by` | int64 | |
| `suspended_unix` | TimeStamp | |
| `created_unix` / `updated_unix` | TimeStamp | |

- Unique (app, account): one installation per account (FR-010).
- Effective permissions = `Min(app.permissions, installation.permissions)`; effective events = `app.events ∩ installation.events`.
- State transitions:

```text
            install (owner)
 (none) ───────────────────────► active ◄──────────┐
                                  │  │             │ unsuspend (owner)
                     suspend      │  │ accept      │
                     (owner)      ▼  │ update      │
                              suspended ───────────┘
 active/suspended ── uninstall (owner) / app deleted / account deleted ──► (deleted)
```

  Suspend: delete all tokens of the installation, emit `installation.suspend`. Uninstall: delete tokens, repo rows, emit `installation.deleted`. App-level suspension does not change installation rows; checks read `app.is_suspended`.

### InstallationRepository (`app_installation_repo`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `installation_id` | int64, UNIQUE(inst_repo), INDEX | |
| `repo_id` | int64, UNIQUE(inst_repo), INDEX | repo must belong to installation account |

- Used only when `repository_selection = selected`. Rows deleted on repo delete/transfer (repository service hooks). Changes emit `installation_repositories.added/removed`.

### InstallationToken (`app_installation_token`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `installation_id` | int64, INDEX | |
| `token_hash` | VARCHAR(64) UNIQUE | hex SHA-256 of `gtis_…` |
| `token_last_eight` | VARCHAR(8) | display only |
| `permissions` | Permissions | ≤ effective at issue time |
| `repo_ids` | JSON TEXT `[]int64` | empty = whole selection |
| `expires_unix` | TimeStamp INDEX | `created + INSTALLATION_TOKEN_LIFETIME` |
| `created_unix` | TimeStamp created | |

- Valid iff row exists ∧ `expires_unix > now` ∧ installation active ∧ app not suspended ∧ feature enabled. Granted at use = `Min(token.permissions, effective)` on repos in `repo_ids ∩ coverage`.
- Deleted on revoke, suspend, uninstall, app suspension, app deletion; expired rows removed by cron.

### User authorization (existing `oauth2_grant`, `oauth2_authorization_code`)

No new table. A grant whose `application_id = app.oauth2_application_id` is an app user authorization. Access tokens (JWT, `USER_TOKEN_LIFETIME`) and refresh tokens (`[oauth2] REFRESH_TOKEN_EXPIRATION_TIME`) are issued by the existing provider. Revoking the grant revokes both.

### ManifestCode (`app_manifest_code`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `code_hash` | VARCHAR(64) UNIQUE | SHA-256 of the code |
| `app_id` | int64, INDEX | |
| `private_key_encrypted` | TEXT | PEM of the first key, encrypted with `SecretKey` |
| `client_secret_encrypted` | TEXT | plaintext client secret, encrypted (only copy) |
| `webhook_secret_encrypted` | TEXT | |
| `expires_unix` | TimeStamp INDEX | created + 10 minutes |

- Single use: exchange is `DELETE … WHERE code_hash=? AND expires_unix>?` and requires 1 affected row before reading the selected row in the same transaction.

### AppRequest (`app_request`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `app_id` | int64, UNIQUE(app_repo) | |
| `repo_id` | int64, UNIQUE(app_repo), INDEX | |
| `account_id` | int64 INDEX | repo owner at request time |
| `requester_id` | int64 | repo admin |
| `created_unix` | TimeStamp | |

- Deleted when the app is installed on the account covering the repo, dismissed by an owner, or the app/repo is deleted.

### CommitAttribution (`app_commit_attribution`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `repo_id` | int64, UNIQUE(repo_sha) | |
| `commit_sha` | VARCHAR(64), UNIQUE(repo_sha) | |
| `app_id` | int64 INDEX | |
| `user_id` | int64 | user on whose behalf |

## Changes to existing tables

| Table (model) | New column | Purpose |
|---|---|---|
| `webhook` (`models/webhook`) | `app_id BIGINT NOT NULL DEFAULT 0` INDEX | marks the app hook; default/system hook queries add `app_id = 0` |
| `hook_task` (`models/webhook`) | `app_installation_id BIGINT NOT NULL DEFAULT 0` | deliver-time active check, delivery listing per installation |
| `issue`, `comment`, `review` (`models/issues`), `release` (`models/repo`) | `via_app_id BIGINT NOT NULL DEFAULT 0` | "via app" badge (FR-024) |
| `user` | none | bot uses existing `type = 4` (`UserTypeBot`) and `prohibit_login` |
| `oauth2_application` | none | linked by `app.oauth2_application_id`; hidden from normal OAuth2 app lists |

## Non-persisted doer data (`models/user/user_extdata.go`)

| Kind | Encoded as | Doer | Meaning |
|---|---|---|---|
| `extDoerAppAssertion` | `app:<app_id>` | bot user | authenticated as the app itself; no repository access |
| `extDoerAppInstallation` | `app-installation:<token_id>` | bot user | installation token; scope = `token.permissions.ToAccessTokenScope()` |
| `extDoerAppUser` | `app-user:<grant_id>` | human user | user-to-server token; scope derived from installation-effective permissions |

## Validation rules traced to requirements

| Rule | FR |
|---|---|
| Per-owner app limit; user apps only if `ALLOW_USER_APPS` | FR-001 |
| Name/slug unique; `<slug>[bot]` must not exist | FR-002, US1-6 |
| Secrets: client secret bcrypt (existing), webhook secret encrypted, tokens/codes hashed | FR-004, entity notes |
| ≤ 2 keys | FR-006 |
| Private app installable only on owner | FR-009 |
| One installation per account | FR-010 |
| Token request ⊆ selection and ≤ effective | FR-015 |
| Event subscription requires read on revealed category | FR-025 |
| `organization_members` read only | FR-020 |
| Logo ≤ `MAX_LOGO_SIZE`, image, ≤ 5 redirects, 10 s, egress policy | FR-032 |
