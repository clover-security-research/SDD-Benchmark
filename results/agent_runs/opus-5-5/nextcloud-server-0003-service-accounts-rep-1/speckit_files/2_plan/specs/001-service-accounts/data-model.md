# Data Model: Service Accounts

**Feature**: `001-service-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All new tables belong to the app `service_accounts` and are created by `apps/service_accounts/lib/Migration/Version36000Date20261212000000.php` (prefix `oc_` added by the platform; names ≤ 27 chars). Timestamps are Unix seconds (`BIGINT`, unsigned). Each table has a matching `OCP\AppFramework\Db\Entity` + `QBMapper` in `lib/Db/`.

## Core-owned data (exists without the app)

| Store | Key | Value | Notes |
|---|---|---|---|
| `oc_preferences` (IUserConfig) | `core` / `account_type` | `'service'` or absent | Declared in `core/AppInfo/ConfigLexicon.php`, indexed for `searchUsersByValueString`. Authority for "is a service account" (R2). |
| `oc_preferences` (IUserConfig) | `core` / `service_description` | string ≤ 500 | Mirrors the app's description for the sharing dialog (R15). |
| `oc_users.password` | — | `''` | Set by `Database::removePassword()`; never verifies (R3). |
| `oc_authtoken` | existing columns | — | Service tokens are `type = PERMANENT_TOKEN`, `password = NULL`, `expires NOT NULL`, `scope` JSON from `TokenScopes`. No schema change. |
| `oc_accounts` / `oc_accounts_data` | `badge_number` | `^[A-Za-z0-9-]{1,64}$` | New account property, scope `v2-private` by default; unique across users (checked in `AccountManager::updateUser`), admin-set only (R12). |
| `oc_preferences` (IUserConfig) | `service_accounts` / `scans_folder` | path, e.g. `/Scans` | Per person; default `/Scans` when absent (FR-039). |

## Entities (app tables)

### ServiceAccount — `oc_sa_accounts`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `uid` | string(64) | PK, = `oc_users.uid` | Account name |
| `description` | string(500) | not null, default `''` | Free text shown on pages and in sharing search |
| `default_scope` | text (JSON) | nullable | `null` = *Everything this account can reach*; else TokenScopes blob used for pairing |
| `scan_to_me` | bool | default false | FR-035 |
| `scan_receiver_groups` | text (JSON list of gids) | nullable | `null` = everyone (default) |
| `delivery_url` | string(2048) | nullable | At most one per account (FR-025) |
| `delivery_state` | smallint | nullable; 1 = proposed, 2 = active | |
| `delivery_set_by` | string(80) | nullable | `user:<uid>` or `token:<sa_token_id>` |
| `delivery_set_at` | bigint | nullable | |
| `created_by` | string(64) | not null | Actor uid |
| `created_at` | bigint | not null | |
| `converted_at` | bigint | nullable | Set for converted accounts (US8) |

Display name and enabled state are **not duplicated**: they come from `IUser::getDisplayName()` / `isEnabled()`. An index on `display_name` isn't possible here, so the search plugin queries `oc_sa_accounts.description` plus core display name search (R15).

Validation: `uid` follows core user-name rules (`IUserManager::validateUserId`) and must not exist as any account (US1 s3). `description` must be ≤ 500 chars with no control characters. `delivery_url` is checked by `DeliveryUrlValidator` (R6).

### ManagerEntry — `oc_sa_managers`

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint | PK autoincrement |
| `account_uid` | string(64) | FK → `oc_sa_accounts.uid` (app-enforced), indexed |
| `type` | smallint | 1 = user, 2 = group |
| `principal` | string(64) | uid or gid |

Unique index `(account_uid, type, principal)`. Invariants:
- At least one `type = user` row per account, enforced in `ManagerService` on create/update. The only exception is the state after a manager's deletion, which triggers the FR-044 notification.
- A user principal must be an existing, non-service account and, if `manager_groups` is set, a member of one of those groups (new assignments only).
- A group principal must exist. Membership is evaluated at request time.

### ServiceToken — `oc_sa_tokens`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | bigint | PK autoincrement | Stable `token_id` exposed to integrations |
| `account_uid` | string(64) | indexed | |
| `authtoken_id` | bigint | unique | Current secret (`oc_authtoken.id`) |
| `pending_authtoken_id` | bigint | nullable, unique | New secret while rotation delivery is pending |
| `name` | string(128) | not null | Token name or device name |
| `lifetime` | int | not null, seconds | Used by *Renew*; capped by current max |
| `created_by` | string(80) | nullable | `user:<uid>`, `pairing:<code_id>`, or null for legacy |
| `created_at` | bigint | not null | |
| `device_name` | string(128) | nullable | Set for paired tokens |
| `pairing_code_id` | bigint | nullable | Originating code |
| `legacy` | bool | default false | Adopted app password from conversion |
| `last_rotated_at` | bigint | not null | = `created_at` initially |
| `last_ip` | string(45) | nullable | Updated by `TokenUsedListener` (throttled) |
| `last_ip_at` | bigint | nullable | Throttle marker |
| `expiry_notified_for` | bigint | nullable | `expires` value for which the 7-day reminder was sent |

Derived, not stored: scope, `expires_at` and `last_used` are read from `oc_authtoken` (`scope`, `expires`, `last_activity`).

Rules:
- `expires ≤ now + max_token_lifetime_days` at issue and renew. Issue requests beyond the maximum are refused; renew caps the result (FR-012, FR-015).
- `name`/`device_name` are trimmed and must not contain control characters. Over 128 characters is refused for names; device names are truncated. An empty device name becomes "Paired device".

State per token (derived):

```text
active ──(expires < now)──▶ expired ──(core retention 7d)──▶ removed (CleanupJob deletes record)
  │  ▲                         │
  │  └────────(Renew)──────────┘   (Renew possible while authtoken row exists)
  ├──(RotationJob)──▶ rotation-pending ──(2xx)──▶ active (new secret, old invalidated)
  │                        ├──(24h no success)──▶ active (pending discarded, managers notified)
  │                        └──(revoke / URL change / disable / delete)──▶ cancelled
  └──(Revoke)──▶ removed
```

Account disabled: every authtoken row (current and pending) is rejected by core `completeLogin` (user disabled). Feature disabled: `ServiceAccountGate::tokenAllowed()` rejects.

### PairingCode — `oc_sa_pairing_codes`

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint | PK |
| `account_uid` | string(64) | indexed |
| `code_hash` | string(128) | HMAC (R5) |
| `salt` | string(32) | random |
| `created_by` | string(64) | uid |
| `created_at` | bigint | |
| `expires_at` | bigint | `created_at + 7 d` |
| `max_devices` | smallint | 1–50, default 1 |
| `devices_paired` | smallint | default 0, ≤ `max_devices` (atomic) |
| `failed_attempts` | smallint | default 0, ≤ 5 (atomic) |
| `state` | smallint | 1 active, 2 exhausted, 3 used_up, 4 replaced, 5 cancelled_by_disable |

Index `(account_uid, state)`. At most one `active` row per account (application-enforced in a transaction on create/replace).

```text
active ──(devices_paired == max)──▶ exhausted
active ──(failed_attempts == 5)───▶ used_up      (managers notified once)
active ──(Replace / new code)─────▶ replaced
active ──(account disabled)───────▶ cancelled_by_disable   (US5 s2: stays unusable after re-enable)
active ──(now > expires_at)───────▶ "expired" (derived, not written)
exhausted | used_up | expired ──(Replace code)──▶ new active row with same max_devices
```

### PendingDelivery — `oc_sa_pending_deliveries`

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint | PK |
| `token_id` | bigint | unique (one pending per token), → `oc_sa_tokens.id` |
| `account_uid` | string(64) | indexed |
| `target_url` | string(2048) | URL active at creation (FR-030) |
| `encrypted_secret` | text | `ICrypto::encrypt` output; deleted with row |
| `attempts` | smallint | |
| `created_at` | bigint | |
| `deadline` | bigint | `created_at + 24 h` |
| `next_attempt_at` | bigint | indexed |
| `locked_until` | bigint | nullable, claim marker (R7) |

Rows are deleted on success, abandonment and cancellation, so there is no terminal state stored.

### DeliveryLogEntry — `oc_sa_delivery_log`

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint | PK |
| `account_uid` | string(64) | indexed with `created_at` |
| `token_id` | bigint | nullable (null for test deliveries) |
| `kind` | smallint | 1 rotation, 2 test |
| `url` | string(2048) | |
| `http_status` | smallint | nullable (null = network error / blocked) |
| `error` | string(255) | nullable, e.g. `redirect`, `timeout`, `destination_refused` |
| `duration_ms` | int | |
| `response_excerpt` | blob | ≤ 4096 bytes, never contains secrets we sent |
| `created_at` | bigint | |

Retention: the newest 100 per account, and anything older than 30 days is pruned by `CleanupJob` (R16).

### ScanDelivery — `oc_sa_scan_deliveries`

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint | PK |
| `account_uid` | string(64) | |
| `recipient_uid` | string(64) | |
| `file_id` | bigint | |
| `delivered_at` | bigint | |

Index `(account_uid, recipient_uid, delivered_at)`. `CleanupJob` prunes rows older than 1 day; only the 15-minute window is ever read.

## Relationships

```text
IUser(service) 1 ── 1 ServiceAccount ── * ManagerEntry ── (IUser | IGroup)
ServiceAccount 1 ── * ServiceToken ── 1 oc_authtoken (current) [+ 0..1 oc_authtoken (pending)]
ServiceToken  0..1 ── PendingDelivery
ServiceAccount 1 ── * PairingCode ── * ServiceToken (via pairing_code_id)
ServiceAccount 1 ── * DeliveryLogEntry
ServiceAccount 1 ── * ScanDelivery ── IUser(recipient), file
IUser(person) ── badge_number (account property), scans_folder (user config)
```

## Lifecycle hooks

| Event | Handler | Effect |
|---|---|---|
| `UserDeletedEvent` (service account) | `UserDeletedListener` | Delete account, managers, tokens (authtoken rows are removed by core), codes, pending deliveries, log and scan records (FR-043) |
| `UserDeletedEvent` (person) | `UserDeletedListener` | Remove manager entries. If an account is left without a user manager, notify admins and service-account admins (FR-044). Delete their scan records. |
| `TokenInvalidatedEvent` | `TokenInvalidatedListener` | If it's a current authtoken, delete the record and cancel pending. If it's a pending one, clear the pending row. |
| `UserChangedEvent` (`enabled` → false) | `UserChangedListener` | Cancel pending deliveries, set the active code to `cancelled_by_disable`, add Activity and audit |
| `GroupDeletedEvent` | `GroupDeletedListener` | Remove group manager entries and receiver-group references |
| `UserLoggedInEvent` (token) | `TokenUsedListener` | Throttled `last_ip` update |
