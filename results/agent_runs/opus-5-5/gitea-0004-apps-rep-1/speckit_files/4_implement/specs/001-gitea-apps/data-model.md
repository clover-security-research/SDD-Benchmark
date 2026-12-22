# Data Model: Gitea Apps

XORM structs in a new package `models/app` (singular sub-package per `docs/guidelines-backend.md`), registered with `db.RegisterModel`. Schema changes ship as migrations in `modelmigration/v29/` (next numbers after 369). Timestamps are `timeutil.TimeStamp`. JSON columns use `xorm:"JSON TEXT"`.

## Shared value types (`models/app/permission.go`)

- `PermissionLevel`: `none` | `read` | `write` (stored as string).
- `Permissions`: `map[PermissionCategory]PermissionLevel` with categories `metadata` (always `read`), `contents`, `issues`, `pull_requests`, `commit_statuses`, `releases`, `packages`, `organization_members` (max `read`).
  - `Min(a, b Permissions) Permissions`, `IsSubset(of)`, `Increases(from) []Change`, `Reductions(from) []Change`.
  - `ToAccessTokenScope()` → derived `auth_model.AccessTokenScope` (see research R2) for `tokenRequiresScopes`.
  - `UnitModes()` → `map[unit.Type]perm.AccessMode`.
- `Events`: sorted `[]string` of `push`, `create`, `delete`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `release`, `status`, `repository`, `member`. Each event has a required permission (contracts/webhook-events.md); an app cannot subscribe to an event whose permission it lacks.
- `RepositorySelection`: `all` | `selected`.

## App (`app`)

| Field | Type / tag | Notes |
|---|---|---|
| ID | `pk autoincr` | Shown as **App ID** |
| OwnerID | `INDEX NOT NULL` | user or organization |
| BotUserID | `UNIQUE NOT NULL` | `user.id` of `<slug>[bot]` |
| OAuth2ApplicationID | `UNIQUE NOT NULL` | client ID/secret, callback addresses (`RedirectURIs`) |
| WebhookID | `UNIQUE NOT NULL` | hidden `webhook` row with `app_id` set |
| Slug | `VARCHAR(39) UNIQUE NOT NULL` | `^[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?$`; immutable |
| Name | `VARCHAR(255) NOT NULL` | unique per instance (case-insensitive), slug derived from it at creation |
| Description | `TEXT` | |
| HomepageURL | `TEXT` | http(s) |
| Logo | `VARCHAR(64)` | hash key in `storage.Avatars`; empty = identicon |
| LogoURL | `TEXT` | source address, re-fetched only on change |
| Permissions | `Permissions JSON TEXT` | requested (current) permissions |
| Events | `Events JSON TEXT` | requested (current) events |
| IsPublic | `bool NOT NULL DEFAULT false` | private = installable only on owner |
| IsSuspended | `bool NOT NULL DEFAULT false` | instance-wide, site admin only |
| SuspendedByID / SuspendedUnix | | |
| CreatedUnix / UpdatedUnix | `created` / `updated` | |

Validation: count of apps per OwnerID < `setting.Apps.MaxAppsPerOwner`; `ALLOW_USER_APPS` checked when the owner is an individual; doer must be the user or an owner of the org; webhook URL and callback URLs pass `egress.NewWebhookPolicy().CheckHost` (FR-007); every event's required permission ≥ read.

Webhook secret, URL and active flag live on the linked `webhook` row (`Secret`, `URL`, `IsActive`, `ContentType=json`, `HTTPMethod=POST`, `Type=gitea`, `HookEvent` mirrors accepted events per installation at delivery time).

## App key (`app_key`)

| Field | Type | Notes |
|---|---|---|
| ID | pk | |
| AppID | `INDEX NOT NULL` | |
| Fingerprint | `VARCHAR(100) UNIQUE` | `SHA256:<base64>` of the DER public key |
| PublicKeyPEM | `TEXT NOT NULL` | |
| LastUsedUnix | | updated at most once per minute |
| CreatedUnix | `created` | |

Rules: at most 2 rows per AppID (checked inside `db.WithTx` with a count on the app row locked via conditional update of `app.updated_unix`); private key never stored; deletion is a hard delete, effective immediately for assertions.

## Installation (`app_installation`)

| Field | Type | Notes |
|---|---|---|
| ID | pk | installation identifier |
| AppID | `UNIQUE(app_account) NOT NULL` | |
| AccountID | `UNIQUE(app_account) INDEX NOT NULL` | user or org; one installation per app per account (FR-014) |
| RepositorySelection | `VARCHAR(10)` | `all` / `selected` |
| Permissions | `JSON TEXT` | accepted permissions |
| Events | `JSON TEXT` | accepted events |
| InstallerID | | doer at install time (kept if they leave the org) |
| SuspendedByID / SuspendedUnix | | `SuspendedUnix > 0` ⇒ suspended |
| CreatedUnix / UpdatedUnix | | |

States:

```text
(none) --install--> active --suspend--> suspended --unsuspend--> active
active|suspended --uninstall--> (deleted: rows, repos, tokens removed; lifecycle event sent)
```

"Active" for any check = row exists ∧ `SuspendedUnix == 0` ∧ `!app.IsSuspended` ∧ `setting.Apps.Enabled`.

Install rules: app public, or `app.OwnerID == AccountID`; doer is the user (individual account) or an org owner; same rules for UI, API and direct links (single service function `app_service.Install`).

Pending change = `app.Permissions.Increases(installation.Permissions)` ∪ new events. Accept copies app values into the installation.

## Installation repository (`app_installation_repo`)

| Field | Type | Notes |
|---|---|---|
| ID | pk | |
| InstallationID | `UNIQUE(inst_repo) NOT NULL` | |
| RepoID | `UNIQUE(inst_repo) INDEX NOT NULL` | |

Only for `selected` installations. Rows removed on repository delete/transfer. Repositories must be owned by the installation account when added.

## Installation token (`app_installation_token`)

| Field | Type | Notes |
|---|---|---|
| ID | pk | |
| InstallationID | `INDEX NOT NULL` | |
| TokenHash | `UNIQUE` | salted SHA-256, like `access_token` |
| TokenSalt | | |
| TokenLastEight | `INDEX` | |
| Permissions | `JSON TEXT` | fixed at issue, ≤ installation accepted permissions |
| RepoIDs | `JSON TEXT` | nil = whole current selection; otherwise fixed subset |
| ExpiresUnix | `INDEX NOT NULL` | ≤ issue + `INSTALLATION_TOKEN_EXPIRATION` (≤ 1 h) |
| CreatedUnix | `created` | |

Effective access per request: see research R2. Revocation = delete row. Cron deletes expired rows.

## Manifest draft (`app_manifest_draft`)

| Field | Type | Notes |
|---|---|---|
| ID | pk | |
| UUID | `VARCHAR(40) UNIQUE` | in the confirmation URL |
| OwnerName | | from the POST route (user or org); resolved and authorised on GET |
| Manifest | `TEXT` | raw JSON, ≤ 64 * 1024 bytes |
| State | `TEXT` | echoed to the redirect |
| LogoData | `BLOB` | resized PNG after a successful fetch, else empty |
| CreatedUnix | `created INDEX` | expires after 1 h; cron cleanup |

## Manifest code (`app_manifest_code`)

| Field | Type | Notes |
|---|---|---|
| ID | pk | |
| AppID | `INDEX` | |
| CodeHash | `UNIQUE` | SHA-256 of the code |
| EncryptedPrivateKey | `TEXT` | `secret.EncryptSecret(setting.SecretKey, pem)` |
| EncryptedClientSecret | `TEXT` | |
| EncryptedWebhookSecret | `TEXT` | |
| ExpiresUnix | `INDEX` | created + 10 min |

Exchange = delete-returning (`DELETE ... WHERE code_hash=? AND expires_unix>?` with affected-rows check) so it succeeds once (FR-039).

## Installation request (`app_installation_request`)

| Field | Type | Notes |
|---|---|---|
| ID | pk | |
| AppID | `UNIQUE(app_repo)` | |
| RepoID | `UNIQUE(app_repo) INDEX` | |
| RequesterID | | repository admin |
| CreatedUnix | `created` | |

Removed when the repository becomes covered or the owner dismisses it.

## User authorization

No new table: `oauth2_grant` rows for `app.OAuth2ApplicationID`. Revocation via existing grant deletion. Access tokens remain JWTs signed by the instance key; lifetime from `USER_TOKEN_EXPIRATION`; refresh token 30 days.

## Changes to existing tables

| Table | Change | Why |
|---|---|---|
| `webhook` | `AppID int64 INDEX NOT NULL DEFAULT 0` | app delivery hook; default/system hook queries add `app_id = 0` |
| `notification` | `AppID int64 NOT NULL DEFAULT 0`; new `NotificationSourceApp` | permission-change and app-request notifications |
| `issue`, `comment`, `release`, `review` | `ViaAppID int64 NOT NULL DEFAULT 0` | "via <app>" badge (FR-029) |
| `user` | none | bot accounts use existing `UserTypeBot`; `IsAppBot` resolved through `app.bot_user_id` |

## ExtDoerData kinds (`models/user/user_extdata.go`)

| Kind | Encoding | Permission dispatch |
|---|---|---|
| `extDoerAppInstallation{TokenID}` | `app-installation:<id>` | `access_model.getAppInstallationTokenRepoPermission` |
| `extDoerAppUser{GrantID, AppID}` | `app-user:<grant>:<app>` | `GetIndividualUserRepoPermission` ∩ installation permission |

Both implement `GetDoerTokenScope` via the derived scope and are decoded by `GetDoerPermissionUser` for the pre-receive hook.

## Audit actions (`models/audit/action.go`)

`app:create`, `app:update` (changed fields), `app:delete`, `app:key:add`, `app:key:remove`, `app:suspend`, `app:unsuspend` (instance-wide), `app:installation:create`, `app:installation:delete`, `app:installation:suspend`, `app:installation:unsuspend`, `app:installation:repositories` (added/removed counts and names), `app:installation:permissions:accept`, `app:installation:token:create` (installation, repository count, permissions). No secrets, keys or tokens in any payload.
