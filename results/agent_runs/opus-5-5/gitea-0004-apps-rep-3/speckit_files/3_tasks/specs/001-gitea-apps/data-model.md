# Data Model: Gitea Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables live in a new package `models/app` and are registered with `db.RegisterModel`. Migration 370 in `modelmigration/v29/v370.go` creates them and adds columns to existing tables. Timestamps use `timeutil.TimeStamp`.

## New tables

### `app` — App

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 pk | The **App ID** shown to developers |
| `OwnerID` | int64, index | User or organization that owns the app (FR-001, FR-008) |
| `Name` | varchar(255) | Required; display name |
| `Slug` | varchar(255), unique | Derived from the name: lower-case, `[a-z0-9-]`, 1–64 chars. A clash shows "choose a different name" (AS-1.6) |
| `Description` | text | |
| `HomepageURL` | varchar(1024) | Required, valid `http(s)` URL |
| `LogoHash` | varchar(255) | Path key in `storage.Avatars` (`app/<hash>`); empty means the default logo |
| `LogoURL` | varchar(1024) | Last source URL, if downloaded (FR-039) |
| `Permissions` | text (JSON `AppPermissions`) | Current requested permissions (FR-005) |
| `Events` | text (JSON `[]HookEventType`) | Subscribed events (FR-030) |
| `CallbackURLs` | text (JSON `[]string`) | ≥1 for install redirects and OAuth2; mirrored to the OAuth2 app's `RedirectURIs` |
| `IsPublic` | bool | Visibility (FR-009) |
| `BotUserID` | int64, unique | → `user.id` (`<slug>[bot]`) |
| `OAuth2ApplicationID` | int64, unique | → `oauth2_application.id` (client credentials, R7) |
| `WebhookID` | int64, unique | → `webhook.id` (app hook row, R9) |
| `WebhookSecretEncrypted` | text | `secret.EncryptSecret(SecretKey, …)`; never shown again (FR-007) |
| `KeyCount` | int | Active key count; a conditional update guards ≤ 2 (FR-006) |
| `SuspendedUnix` | timestamp, index | 0 = active. Instance-wide suspension (FR-047) |
| `SuspendedByID` | int64 | Admin who suspended |
| `CreatedUnix` / `UpdatedUnix` | timestamp | |

Validation:

- An owner may have at most `MAX_APPS_PER_OWNER` apps, checked in the create transaction.
- User owners are refused when `ALLOW_USER_APPS = false`.
- Only owners of an organization may create apps under it.
- Webhook URL and callback URLs must be `http(s)` URLs.
- Unknown permission categories or levels, and unknown events, are refused.

### `app_key` — App key

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 pk | |
| `AppID` | int64, index | → `app.id` |
| `Fingerprint` | varchar(255) | Unique together with `AppID`. SHA-256 of the PKIX DER; used as the JWT `kid` |
| `PublicKeyPEM` | text | PKIX PEM. The private key is never stored |
| `CreatedUnix` | timestamp | |

Deletion is immediate. JWT verification loads `WHERE app_id = ? AND fingerprint = ?` (R6).

### `app_installation` — Installation

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 pk | `installation_id` |
| `AppID` | int64 | Unique together with `OwnerID` (FR-013) |
| `OwnerID` | int64, index | Account the app is installed on |
| `InstallerID` | int64 | Who installed it. Informational; it survives the installer leaving |
| `RepositorySelection` | int (enum) | `All = 1`, `Selected = 2` (FR-011) |
| `AcceptedPermissions` | text (JSON `AppPermissions`) | The ceiling accepted by owners (R14) |
| `AcceptedEvents` | text (JSON) | Events at last acceptance, used for the **Updated** marks |
| `SuspendedUnix` | timestamp, index | 0 = active |
| `SuspendedByID` | int64 | |
| `CreatedUnix` / `UpdatedUnix` | timestamp | |

Derived values (not stored):

- `EffectivePermissions = min(app.Permissions, AcceptedPermissions)` per category.
- `PendingPermissions` = the categories where `app > accepted`.
- An installation is **active** when `SuspendedUnix == 0 && app.SuspendedUnix == 0`.

### `app_installation_repo` — Installation repository

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 pk | |
| `InstallationID` | int64 | Unique together with `RepoID` |
| `RepoID` | int64, index | Repository must belong to `installation.OwnerID` |

Only used when `RepositorySelection = Selected`. Rows are removed on repository delete or transfer (R17).

### `app_installation_token` — Installation token

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 pk | |
| `InstallationID` | int64, index | |
| `TokenHash` | varchar(255), unique | `HashToken(token, salt)` |
| `TokenSalt` | varchar(255) | |
| `TokenLastEight` | varchar(255), index | Lookup key; the only part ever shown (FR-024) |
| `Permissions` | text (JSON `AppPermissions`) | ≤ effective permissions at issue time (FR-019, FR-020) |
| `AllRepos` | bool | True only for an un-narrowed token on an *All* installation (R4) |
| `RepoIDs` | text (JSON `[]int64`) | Explicit list when `AllRepos = false`; ≤ 500 when narrowed |
| `ExpiresUnix` | timestamp, index | `min(now + INSTALLATION_TOKEN_LIFETIME, now + 1h)` (FR-021) |
| `CreatedUnix` | timestamp | |

A token is **valid** when it exists, `ExpiresUnix > now`, and its installation is active. Revocation deletes the row.

### `app_manifest_code` — Manifest code

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 pk | |
| `CodeHash` | varchar(255), unique | sha256 of a 32-byte random code; the code is single-use |
| `AppID` | int64 | |
| `SecretsEncrypted` | text | JSON `{client_secret, webhook_secret, pem}` encrypted with `SecretKey` |
| `ExpiresUnix` | timestamp, index | `created + 10 min` |

Exchange is `DELETE … WHERE code_hash = ? AND expires_unix > now`, and only one row affected counts as success (R13).

### `app_installation_request` — Request from a repository admin

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 pk | |
| `AppID`, `OwnerID`, `RepoID` | int64 | Unique together |
| `RequesterID` | int64 | Must be an admin of `RepoID` |
| `CreatedUnix` | timestamp | |

## Value types (`models/app/permissions.go`)

- `AppPermissionCategory` (string): `metadata`, `contents`, `issues`, `pull_requests`, `statuses`, `releases`, `packages`, `members`. The names match the GitHub keys where they exist (`statuses`, `pull_requests`, `members`).
- `AppPermissions` (`map[AppPermissionCategory]perm.AccessMode`), with these rules:
  - It is marshalled as `{"contents":"write"}`, with levels `none`, `read` or `write`.
  - `metadata` is always `read`. `members` is at most `read`.
  - Methods: `Min(other)`, `Covers(other)` (for narrowing checks), `Diff(other)` (the **Updated** lines) and `ToAccessTokenScope()` (R5).

## Changes to existing tables

| Table | Column | Purpose |
|---|---|---|
| `webhook` | `app_id BIGINT NOT NULL DEFAULT 0`, index | Marks the app hook row. `app_id = 0` is added to the system, default and admin hook queries (R9) |
| `hook_task` | `installation_id BIGINT NOT NULL DEFAULT 0` | Installation of an app delivery. Used to inject the `installation` object and to check suspension at delivery |
| `issue` | `via_app_id BIGINT NOT NULL DEFAULT 0` | "via <app>" badge (R8) |
| `comment` | `via_app_id BIGINT NOT NULL DEFAULT 0` | Same |
| `release` | `via_app_id BIGINT NOT NULL DEFAULT 0` | Same |
| `review` | `via_app_id BIGINT NOT NULL DEFAULT 0` | Same |

No change is needed to `user` (bots use the existing `type = 4` and `prohibit_login`), to `oauth2_application` or to `oauth2_grant` (linked from `app`).

## In-memory credential context (`models/user/user_extdata.go`)

| Kind | Encoded form | Set by | Used by |
|---|---|---|---|
| `extDoerAppInstallationToken{TokenID}` | `app-installation-token:<id>` | `services/auth` installation token method | `GetDoerRepoPermission` app branch (R1), package access, org member listing, audit credential |
| `extDoerAppUser{GrantID, AppID}` | `app-user:<grantID>:<appID>` | `services/auth` OAuth2/Basic when the grant belongs to an app | intersection branch (R7), `GetDoerViaAppID` (R8) |

`GetDoerPermissionUser` decodes these by prefix for `id > 0`, so the git hooks and LFS rebuild the same doer.

## Relationships

```text
user/org (owner) 1──* app 1──1 user (bot, type=Bot)
                      │  1──1 oauth2_application ──* oauth2_grant (user authorizations)
                      │  1──1 webhook (app_id) ──* hook_task (installation_id)
                      │  1──* app_key (≤2)
                      │  1──* app_manifest_code
                      └──* app_installation (≤1 per account) ──* app_installation_repo ──1 repository
                                                             ──* app_installation_token
                                                             ──* app_installation_request (by account+app)
```

## State transitions

**App**

```text
active ──admin suspend──▶ suspended ──admin unsuspend──▶ active
  │                         │
  └──────── delete ─────────┴──▶ (rows removed; bot user kept with IsActive=false)
```

While suspended, App JWTs, installation tokens and user tokens are rejected, nothing is delivered, and new installs are refused.

**Installation**

```text
(none) ──install──▶ active ──owner suspend──▶ suspended ──owner unsuspend──▶ active
                      │                          │
                      └────────── uninstall ─────┴──▶ (rows + tokens removed; installation.deleted delivered)
```

Each transition delivers its lifecycle event (FR-033). Deliveries are skipped while suspended, except for `installation.suspended`, which is sent at the moment of suspension. Tokens issued before a suspension are deleted when it happens, so they don't come back after unsuspending (AS-4.2).

**Pending permissions**

```text
app.Permissions raised ──▶ pending (notify owners) ──owner accepts──▶ accepted = app.Permissions
app.Permissions lowered ──▶ effective drops immediately (notify owners)
```

**Manifest code**: `issued ──exchange (≤10 min, once)──▶ deleted`, and `issued ──expiry──▶ cron deleted`.
