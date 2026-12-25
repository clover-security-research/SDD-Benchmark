# Data Model: Gitea Apps

**Feature**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Entities come from the spec's Key Entities section. Storage choices follow
[research.md](research.md). Field types are logical; the Go structs use XORM tags
under `models/app` (new package) and follow the conventions in `docs/guidelines-backend.md`.

## Existing rows touched

| Table | Change | Why |
|---|---|---|
| `user` | Bot rows with `type = bot` and login `<slug>[bot]` | Bot account (FR-005). The login check skips brackets for bot type only (research R1). |
| `oauth2_application` | Optional link to one `app` (`app_id`, unique, nullable) | Client credentials for user authorization (R2). |
| `hook_task` | New `installation_id` (nullable, indexed) | Installation-scoped deliveries (R9). |

## App

Registered integration.

| Field | Type | Rules |
|---|---|---|
| `id` | int | primary key |
| `owner_id` | int | user or organization that registered the app; indexed |
| `bot_user_id` | int | the bot account row, unique |
| `oauth2_application_id` | int | unique, nullable, link to the client credentials (R2) |
| `slug` | string | unique across the instance (FR-005); lowercase letters, digits and hyphens; must not start or end with a hyphen; length 1–39 |
| `name` | string | required, trimmed, bounded length |
| `description` | text | optional |
| `homepage_url` | string | optional, valid absolute http(s) URL |
| `logo_avatar_hash` | string | optional, points at the stored 256×256 image (R11) |
| `webhook_url` | string | valid absolute http(s) URL; empty disables deliveries |
| `webhook_secret` | string | encrypted at rest, same as other webhook secrets |
| `callback_urls` | text | list of absolute http(s) URLs for the authorization flow |
| `permissions` | JSON | map of category → `none`, `read` or `write` (FR-035); `metadata` is always `read` |
| `events` | JSON | subset of the 12 subscribable events (FR-023) |
| `visibility` | enum | `private` or `public` (FR-002) |
| `suspended_by_admin` | bool | instance-wide suspension (FR-017) |
| `suspended_by_owner_state` | bool | set when the owner account is deactivated or deleted (A-12) |
| `created_unix`, `updated_unix` | timestamp | |

**Limits**: at most `[apps] MAX_APPS_PER_OWNER` apps per owner (FR-001, default 100).

**Validation**: `permissions` must use only the defined categories and levels. `events`
must use only the subscribable events. A permission or event change is detected by
comparing the old and new JSON, and a change to name, description, logo, homepage or
webhook settings alone is not one (FR-027).

## AppKey

Signing key for app authentication.

| Field | Type | Rules |
|---|---|---|
| `id` | int | primary key |
| `app_id` | int | indexed |
| `fingerprint` | string | unique per app; shown in settings (FR-003) |
| `public_key_pem` | text | the only key material stored |
| `active` | bool | deleting a key sets this to false in the same transaction |
| `created_unix`, `last_used_unix` | timestamp | |

**Rules**: at most two active keys per app (FR-003). The private key is generated once
and returned only through the manifest exchange or the one-time display, and it is
never stored (FR-030). Deleting a key takes effect at once because each request looks up
the key by `(app_id, fingerprint)` and checks `active` (FR-004).

## AppInstallation

An app installed on one account.

| Field | Type | Rules |
|---|---|---|
| `id` | int | primary key |
| `app_id` | int | indexed |
| `account_id` | int | user or organization that installed the app; unique with `app_id` (FR-007) |
| `installer_id` | int | user who installed it; kept for audit |
| `all_repositories` | bool | true means "All repositories" (FR-013) |
| `approved_permissions` | JSON | snapshot of permissions the owner accepted (R5) |
| `approved_events` | JSON | snapshot of events the owner accepted |
| `suspended` | bool | owner suspension (FR-014) |
| `created_unix`, `updated_unix` | timestamp | |

**Rules**: an installation is removed on uninstall, which also removes its selection and
tokens (FR-016). Its effective permissions are the app's current permissions intersected
with `approved_permissions` (R5).

## AppInstallationRepository

Selection rows, used only when `all_repositories = false`.

| Field | Type | Rules |
|---|---|---|
| `installation_id` | int | unique with `repo_id` |
| `repo_id` | int | indexed |

**Rules**: coverage is computed at check time from the repository's owner and this
selection (R6). Removing a row takes effect at the next request.

## AppInstallationToken

One-hour credential for one installation.

| Field | Type | Rules |
|---|---|---|
| `id` | int | primary key |
| `installation_id` | int | indexed |
| `app_id` | int | the app that requested it, checked against the installation |
| `token_hash` | string | SHA-256 of the token, unique (R4) |
| `repository_ids` | JSON | narrowed list, or empty for the full selection (FR-009) |
| `permissions` | JSON | narrowed permissions, computed at issue (FR-009) |
| `expires_unix` | timestamp | `issued + [apps] INSTALLATION_TOKEN_LIFETIME`, never longer than one hour (FR-008) |
| `revoked` | bool | set by the app revoke endpoint (FR-011) |
| `created_unix`, `last_used_unix` | timestamp | |

**Rules**: a request is refused when the row is revoked or expired, the installation is
suspended, or the app is suspended (FR-015, FR-017). Rows are kept until expiry plus the
audit retention window (A-8, value set in tasks).

## UserAuthorization

Link between an app and a user who approved it.

| Field | Type | Rules |
|---|---|---|
| `app_id`, `user_id` | int | unique pair |
| `grant_id` | int | the OAuth2 grant behind the user token (R8) |
| `created_unix`, `updated_unix` | timestamp | |

Access is computed as the lower of the user's permission and the installation grant on
covered, readable repositories (FR-020, FR-021). The user token's refresh window is 30
days from issue (FR-019).

## ManifestCode

Single-use code that stands for a manifest-created app until exchanged.

| Field | Type | Rules |
|---|---|---|
| `id` | int | primary key |
| `code_hash` | string | SHA-256 of the code, unique |
| `app_id` | int | the app created by the confirmation |
| `expires_unix` | timestamp | issued + 10 minutes (FR-030) |
| `used` | bool | set by a conditional update so exactly one exchange wins |

## AppCheckRun

Check run posted by an app (R12).

| Field | Type | Rules |
|---|---|---|
| `id` | int | primary key |
| `repo_id`, `commit_sha` | int, string | indexed together |
| `app_id` | int | the app that posted it |
| `name` | string | matched against required-check names (`StatusCheckContexts`) |
| `status` | enum | `queued`, `in_progress`, `completed` |
| `conclusion` | enum | `success`, `failure`, `neutral`, `cancelled`, `skipped`, `timed_out`; set when completed |
| `details_url`, `summary` | string | optional |
| `created_unix`, `updated_unix` | timestamp | |

## HookTask change

`hook_task.installation_id` is set for app deliveries. The payload is the repository
webhook payload plus an `installation` object with the installation ID and account
(FR-024). Retained and replayed under the existing rules (R9).

## Permission mapping

The category → repository unit mapping in R7 is code, not data. It has one unit test per
category.

## State transitions

**App**: `active` ⇄ `suspended` (admin, or owner state). Deletion removes the app, its
keys, installations, selections, tokens and check runs, and the bot account.

**Installation**: `active` ⇄ `suspended` (owner). Uninstall removes it, which is the same
immediate effect as suspension for existing tokens (FR-016).

**Installation token**: `valid` → `expired` (time), or → `revoked` (app or uninstall or
suspension, checked at use). Revocation and suspension are checked per request, not
stored as a state change (R4).

**Manifest code**: `unused` → `used` (single exchange) or → `expired` (10 minutes).

**App key**: `active` → `inactive` (deleted). At most two active per app.

## Indexes

- `app`: unique `slug`, unique `bot_user_id`, index `owner_id`.
- `app_installation`: unique `(app_id, account_id)`, index `account_id` (used by event fan-out).
- `app_installation_repository`: unique `(installation_id, repo_id)`, index `repo_id`.
- `app_installation_token`: unique `token_hash`, index `(installation_id)`.
- `app_key`: unique `(app_id, fingerprint)`.
- `app_manifest_code`: unique `code_hash`.
- `app_check_run`: index `(repo_id, commit_sha)`.
- `hook_task`: index `installation_id`.

Indexes are declared on the models, since `SyncAllTables` drops undeclared indexes
(`docs/guidelines-backend.md`).
