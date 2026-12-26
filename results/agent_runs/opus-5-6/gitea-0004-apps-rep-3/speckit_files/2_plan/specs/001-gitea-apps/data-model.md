# Data Model: Gitea Apps

New models live in `models/app` (import alias `app_model`). Reasons for the choices are in [research.md](research.md).

## Shared types

**PermissionSet**, embedded with `xorm:"extends"` so that SQL can filter on it. Each column is an access mode: 0 none, 1 read, 2 write. Metadata is always read and not stored.

| Column | Category | Allowed | Repository unit |
|---|---|---|---|
| `perm_contents` | `contents` | none, read, write | Code |
| `perm_issues` | `issues` | none, read, write | Issues |
| `perm_pull_requests` | `pull_requests` | none, read, write | Pull requests |
| `perm_statuses` | `statuses` | none, read, write | own check |
| `perm_releases` | `releases` | none, read, write | Releases |
| `perm_packages` | `packages` | none, read, write | Packages |
| `perm_members` | `members` | none, read | own check, per account |

**EventSet**: `BIGINT` bit mask with fixed bit numbers for the ten events of FR-039.

## New tables

### `app`

| Field | Notes |
|---|---|
| `id` | App ID, used as JWT `iss` |
| `owner_id` | indexed; user or organization; never changes |
| `bot_user_id` | unique |
| `oauth2_application_id` | unique; client id, hashed client secret, callback URLs |
| `webhook_id` | unique; URL, active state and last status |
| `slug` | unique; lower case letters, digits, single hyphens; at most 35 characters so `<slug>[bot]` fits the 40-character username limit; immutable |
| `name`, `homepage_url`, `description` | name at most 100; homepage http or https |
| `webhook_secret_encrypted` | `secret.EncryptSecret` |
| `is_private` | |
| PermissionSet, `events` | what the app requests |
| `consent_revision` | increases when permissions or events change |
| `epoch` | increases on instance-wide suspension |
| `suspended_unix`, `suspended_by_id` | instance-wide suspension |
| `created_unix`, `updated_unix` | |

Rules: at most `MAX_APPS_PER_OWNER` per owner, checked under a per-owner lock. Up to 10 callback URLs, http or https, exact match when used. None is allowed (FR-018 defines that case), but then users cannot authorize the app. An event needs at least read permission for its category (see [webhooks](contracts/webhooks.md)).

### `app_key`

`id` (used as `kid`), `app_id` (indexed), `public_key` (PEM), `fingerprint` (`SHA256:` of the DER public key), `created_by_id`, `created_unix`, `last_used_unix`. At most two per app.

### `app_installation`

| Field | Notes |
|---|---|
| `id` | |
| `app_id`, `account_id` | unique together; `account_id` also indexed |
| `installed_by_id` | information only |
| `all_repositories` | when false, `app_installation_repo` decides, even if empty |
| PermissionSet, `events` | approved; never more than the app requests |
| `reviewed_revision` | app revision the owner last approved or declined |
| `reviewed_snapshot` | JSON of permissions and events at that review, for **Updated** marks |
| `epoch` | increases on suspension |
| `suspended_unix`, `suspended_by_id` | |
| `created_unix`, `updated_unix` | |

### `app_installation_repo`

`id`, `installation_id` + `repo_id` (unique; `repo_id` indexed), `created_unix`. The repository must belong to the account.

### `app_installation_token`

| Field | Notes |
|---|---|
| `id` | |
| `token_hash` | unique, SHA-256 |
| `installation_id`, `key_id` | indexed |
| PermissionSet | granted at issue time |
| `all_repositories` | installation covered all repositories, and the token was not narrowed |
| `is_narrowed` | `app_installation_token_repo` lists its repositories |
| `app_epoch`, `installation_epoch` | must equal the current values |
| `created_unix`, `expires_unix` | `expires_unix` indexed |

### `app_installation_token_repo`

`token_id` + `repo_id`, unique; `repo_id` indexed. At most 500 per token.

### `app_refresh_token`

`id` (named in the refresh JWT), `grant_id` (indexed), `used_unix`, `created_unix`, `expires_unix` (indexed).

### `app_manifest`

| Field | Notes |
|---|---|
| `id`, `draft_hash` | random draft id, hashed, unique |
| `user_id`, `owner_id` | who submitted it and the future owner |
| `content` | normalized JSON exactly as shown |
| `logo` | processed PNG, base64, `LONGTEXT` |
| `redirect_url`, `state` | |
| `app_id`, `key_id` | set on creation |
| `code_hash` | unique when set, SHA-256 |
| `private_key_encrypted` | only between creation and exchange or expiry |
| `expires_unix` | draft: 1 hour; code: 10 minutes |

### `app_request`

`id`, `app_id` + `account_id` + `repo_id` (unique), `requester_id`, `created_unix`. Removed when an installation covers the repository, an owner dismisses it, or app or repository is deleted.

### `app_commit_attribution`

`repo_id` + `commit_sha` (unique), `bot_user_id`.

## Changes to existing tables

| Table | Change |
|---|---|
| `user` | new type value 6, app bot |
| `oauth2_application` | `app_id BIGINT NOT NULL DEFAULT 0`, indexed |
| `webhook` | `app_id BIGINT NOT NULL DEFAULT 0`, indexed |
| `hook_task` | `app_installation_id` (indexed), `app_repo_id`, `app_epoch`, `installation_epoch`, `is_app_lifecycle` |
| `issue`, `comment`, `review`, `release` | `via_app_bot_id BIGINT NOT NULL DEFAULT 0` |
| `notification` | `app_id`, `app_account_id`, `NOT NULL DEFAULT 0` |

Migrations: 370 creates the tables, 371 adds the columns (`modelmigration/v29`, `SyncWithOptions` with `IgnoreDrop...`). Take the next free numbers at implementation time.

## States

**Installation**

```text
(none) --install--> active --suspend--> suspended --unsuspend--> active
active or suspended --uninstall--> (deleted)
```

- `suspend` increases `epoch` and deletes token rows.
- `uninstall` deletes the row, selection and tokens, and removes the bot from protected branch allowlists of the account's repositories.

**Consent**

```text
in sync --app adds--> pending --approve--> in sync
                      pending --decline--> declined --app adds again--> pending
```

Pending means the app requests more than approved and `reviewed_revision < consent_revision`. Declining keeps what was approved; the owner can still approve later.

**App**: active or suspended instance-wide. This overrides every installation state without changing it.

**Manifest**: draft, then created with a code, then row deleted (exchanged or expired). On expiry the unused public key is deleted too.

## When does a credential work?

Installation token: all of

1. `[app] ENABLED`, token not expired.
2. App not suspended and epoch equal; installation not suspended and epoch equal.
3. `app_key` row still exists.
4. For a repository, coverage as in [R-10](research.md#r-10-installation-tokens).

User token: all of

1. `[app]` and `[oauth2]` enabled, JWT valid, grant exists, user active.
2. App not suspended.
3. For a repository, an active installation of the app covers it.
4. Installation grant (`min(approved, requested)`) allows the category, **and** the user's own non-administrator permission allows the action.

## Cleanup

| When | What |
|---|---|
| App deleted | installations, keys, tokens, OAuth2 row with grants and codes, webhook with tasks, manifests, requests. The bot account stays, inactive. |
| Repository deleted or transferred | its selection, token and request rows; commit attribution only on deletion. A transfer also sends the lifecycle event and removes the bot from allowlists. |
| Account deleted | refused while it owns apps, also when purging; otherwise its installations are uninstalled |
| Grant revoked | its refresh tokens |
| Cron, every minute | expired tokens, refresh tokens, drafts and codes |

## Audit actions

Ids are **PRD-check**. `user:` and `organization:` variants use `ScopedActions`.

| Action suffix | Scope |
|---|---|
| `app:add`, `app:update`, `app:remove` | app owner |
| `app:key:add`, `app:key:remove`, `app:secret`, `app:webhook:secret` | app owner |
| `app:installation:add`, `:remove`, `:suspend`, `:unsuspend`, `:repositories`, `:approve`, `:token` | installation account |
| `app:request` | installation account |
| `user:app:grant`, `user:app:revoke` | user |
| `system:app:suspend`, `system:app:unsuspend` | system |

Metadata always includes the app name and id, never secrets.
