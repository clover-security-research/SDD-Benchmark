# Data Model: Service Accounts

**Feature**: `001-service-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All app tables are created by `apps/service_accounts/lib/Migration/Version1000Date20261212000000.php` using `ISchemaWrapper`. Every table has a `bigint` autoincrement `id` unless noted. Table names use the short prefix `sa_` to stay within Nextcloud's identifier-length limits. Timestamps are Unix seconds (`bigint`). Entities extend `OCP\AppFramework\Db\Entity`, and mappers extend `QBMapper`.

## Overview

```text
oc_users ──(core IUserConfig core/account_type=service)── sa_accounts (1:1, PK = uid)
                                                           │
       ┌──────────────┬─────────────────┬─────────────────┼────────────────┬─────────────────┐
       ▼              ▼                 ▼                 ▼                ▼                 ▼
  sa_managers     sa_tokens ──► oc_authtoken      sa_pairing_codes   sa_delivery_log   sa_scan_records
  (user|group)      │  (current + previous row)                                      (recipient uid, file id)
                    └──► sa_pending_secrets (0..1 per token)

  sa_badges (uid ↔ badge, independent of service accounts; recipients are ordinary users)
  oc_preferences service_accounts/scans_folder (per person)
```

---

## Core: service-account flag (existing storage)

| Store | Key | Value | Notes |
|---|---|---|---|
| `IUserConfig` (`oc_preferences`) | app `core`, key `account_type` | `service` or absent | Declared in `core/AppInfo/ConfigLexicon.php` as indexed `ValueType::STRING`. Read by `OC\User\ServiceAccount\ServiceAccountChecker`. Written only by the app's `AccountService` and `ConversionService`. It is never removed: converting back is out of scope. |

## Core: `oc_authtoken` (existing table, unchanged schema)

Service credentials are rows with these properties:

- `uid` = the service account;
- `type` = `PERMANENT_TOKEN`;
- `password` = NULL;
- `expires` > 0;
- `scope` JSON, either `{"filesystem":true}` (everything) or including `"scopes":[...]`;
- `name` = the token name or the device name.

Invariants enforced in core (see [contracts/core-auth.md](./contracts/core-auth.md)):

- A service-account row with `expires = 0`, or of a type other than `PERMANENT_TOKEN`, is never accepted.
- Rows are never created for a service account without an expiry and without the app (R4).

---

## `sa_accounts` — Service account

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `uid` | string(64) | PK | Account name, same as `oc_users.uid`. |
| `description` | string(1000) | not null, default `''` | Shown in the Accounts list and in sharing search. |
| `created_by` | string(64) | nullable | uid of the creator; NULL for a conversion from occ. |
| `created_at` | bigint | not null | |
| `converted` | bool | not null, default false | True if converted from an ordinary account. |
| `scan_enabled` | bool | not null, default false | Scan to me on or off. |
| `scan_recipient_groups` | text | nullable | JSON list of group ids; NULL = everyone. |
| `delivery_url` | string(2048) | nullable | At most one per account (FR-019). |
| `delivery_url_set_by_type` | string(16) | nullable | `manager`, `admin` or `token`. |
| `delivery_url_set_by` | string(64) | nullable | uid of the manager or admin, or the `sa_tokens.id` as a string. |
| `delivery_url_set_at` | bigint | nullable | |
| `registration_window_until` | bigint | nullable | Window for token self-registration (default 24 h). |
| `pair_fail_window_start` | bigint | not null, default 0 | Account-level pairing throttle (R11). |
| `pair_fail_count` | int | not null, default 0 | |

**Validation**:

- `uid` follows the core user-name rules (`IUserManager::validateUserId`) and must not exist yet at creation.
- The display name is stored on the user, not here.
- `description` is at most 1000 characters.
- `delivery_url` must pass `DeliveryDestinationValidator` (R13) when it is saved.
- `scan_recipient_groups` must name existing groups.

**State**: an account is *enabled* or *disabled* through the existing `IUser::setEnabled()`. Nothing is stored here for it.

## `sa_managers` — Manager assignment

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `account_uid` | string(64) | not null, index | → `sa_accounts.uid` |
| `type` | string(8) | not null | `user` or `group` |
| `principal` | string(64) | not null | uid or gid |
| `added_by` | string(64) | nullable | |
| `added_at` | bigint | not null | |

Unique index on (`account_uid`, `type`, `principal`), and an index on (`type`, `principal`) for "accounts I manage".

**Validation and invariants**:

- At least one row with `type='user'` per account, checked in the service inside the same transaction as the change (FR-002, "manager removes themselves").
- Every principal must satisfy the "Who can be a manager" policy at assignment time. With the policy *selected groups*, a user must be in one of them, and a group must be one of them.
- A user manager must not be a service account or a disabled user.

## `sa_tokens` — Service token (metadata)

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | Logical token id. This is the `token_id` in delivery payloads and the API. |
| `account_uid` | string(64) | not null, index | |
| `authtoken_id` | bigint | not null, unique | Current `oc_authtoken.id`. |
| `previous_authtoken_id` | bigint | nullable | Old row, valid only during a pending delivery. |
| `previous_valid_until` | bigint | nullable | ≤ rotation time + 24 h. |
| `name` | string(120) | not null | The token name, or the device name for paired tokens. |
| `kind` | string(8) | not null | `manual`, `paired` or `legacy`. |
| `device_name` | string(120) | nullable | Set for `paired`. |
| `pairing_code_id` | bigint | nullable | → `sa_pairing_codes.id` |
| `created_by` | string(64) | nullable | uid of the manager or admin; NULL for paired (the device) and legacy. |
| `created_at` | bigint | not null | |
| `lifetime` | int | not null | Seconds; used by *Renew*; ≤ the current maximum. |
| `rotation_enrolled` | bool | not null | Default true for `paired`, false otherwise (FR-021). |
| `last_rotated_at` | bigint | not null | Starts at `created_at`. |
| `reminder_sent_at` | bigint | nullable | Reset when the token is renewed. |
| `last_ip` | string(45) | nullable | Updated from `TokenUsedEvent` (R7). |

**Derived, not stored**: `expires`, `last_used` (`last_activity`) and `scope` are read from `oc_authtoken`.

**Validation**:

- `name` is 1–120 characters, after trimming.
- `expires` is at most `now + max_token_lifetime` at issue time. A request beyond that is rejected with 400 and the maximum in the error (FR-008; the spec allows either rejecting or capping, and the plan chooses to reject).
- The scope is validated with `TokenScopes::updateScope()`.

**State transitions**:

```text
issued ──renew──► issued (expires = now + min(lifetime, max))
issued ──rotate (auto)──► rotating (previous row valid ≤ 24 h)
rotating ──2xx delivery──► issued (previous row deleted)
rotating ──24 h elapsed──► issued (previous row deleted, managers notified)
issued|rotating ──revoke──► (rows deleted: authtoken current + previous, pending secret, sa_tokens)
issued ──expires──► expired (rejected by core; deleted by TokenCleanupJob and the app's daily cleanup)
any ──account disabled──► suspended (rejected; rows kept) ──account enabled──► previous state
```

Self-rotation through `/core/apppassword/rotate` replaces the hash in place and keeps `expires`. Neither row nor state changes.

## `sa_pending_secrets` — Secret waiting for delivery

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `token_id` | bigint | PK | → `sa_tokens.id` (one pending secret per token) |
| `secret_encrypted` | text | not null | `ICrypto::encrypt` of the new secret. |
| `created_at` | bigint | not null | |
| `next_attempt_at` | bigint | not null | Backoff schedule (R14). |
| `attempts` | int | not null, default 0 | |

The row is deleted on delivery success, at window end, on revoke, on account delete, and when delivery is turned off instance-wide.

## `sa_pairing_codes` — Pairing code

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `account_uid` | string(64) | not null, index | |
| `code_hash` | string(64) | not null | HMAC-SHA256 hex (R11). The plaintext code is shown once. |
| `created_by` | string(64) | not null | |
| `created_at` | bigint | not null | |
| `expires_at` | bigint | not null | created + 7 days |
| `max_devices` | smallint | not null | 1–50, default 1 |
| `devices_paired` | smallint | not null, default 0 | Changed only by conditional UPDATE. |
| `failed_attempts` | smallint | not null, default 0 | Changed only by conditional UPDATE; limit 5. |
| `scope` | text | nullable | JSON scopes list; NULL = everything. |
| `state` | string(10) | not null | `active`, `used_up`, `expired` or `replaced` |

**Invariants**:

- At most one `active` code per account, enforced in a transaction by the service.
- `devices_paired ≤ max_devices` and `failed_attempts ≤ 5` hold under concurrency, because the counters only change through `UPDATE … WHERE counter < limit`.

**State transitions**:

```text
active ──devices_paired reaches max_devices──► used_up
active ──failed_attempts reaches 5──► used_up (+ notify managers, audit "pairing failure", activity "code used up")
active ──now > expires_at──► expired (evaluated lazily; persisted by daily job)
active|used_up|expired ──create new / Replace code──► replaced (new row created with same max_devices + scope)
```

## `sa_delivery_log` — Delivery attempt

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `account_uid` | string(64) | not null, index | |
| `token_id` | bigint | nullable | NULL for a test delivery. |
| `kind` | string(8) | not null | `rotation` or `test` |
| `url` | string(2048) | not null | The final URL attempted. |
| `http_status` | smallint | nullable | NULL when there was no response (timeout, refused, destination blocked). |
| `error` | string(255) | nullable | For example `redirect to other origin`, `destination not allowed`, `timeout`. |
| `duration_ms` | int | not null | |
| `response_excerpt` | text | nullable | The first 4096 bytes of the body, stored as is. Returned only to managers, admins and the account's own tokens. |
| `created_at` | bigint | not null, index | Purged after 90 days. |

## `sa_scan_records` — Scan delivery record

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `account_uid` | string(64) | not null | |
| `recipient_uid` | string(64) | not null | |
| `file_id` | bigint | not null | `oc_filecache.fileid` |
| `created_at` | bigint | not null | |

There is an index on (`account_uid`, `recipient_uid`, `created_at`). Rows older than 24 hours are purged daily. They are never used past the window anyway.

**Access rule**:

- List and download require a row for (calling account, recipient, file id) with `created_at ≥ now − 24h`.
- The file must still be inside the recipient's *current* Scans folder (`Folder::getById` + `isSubNode`).
- The list returns at most 5 rows, newest first.

## `sa_badges` — Badge number

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `uid` | string(64) | PK | A person (never a service account). |
| `badge` | string(64) | not null, **unique** | Trimmed; `[A-Za-z0-9-]{1,64}`. |
| `updated_by` | string(64) | not null | |
| `updated_at` | bigint | not null | |

A unique-constraint violation is returned as "badge number already in use". The row is deleted when the user is deleted.

## Person preferences

| Store | Key | Notes |
|---|---|---|
| `IUserConfig` app `service_accounts`, key `scans_folder` | string path, default `/Scans` | Declared in the app `ConfigLexicon`. It is validated on save as an existing folder inside the user's own files, not inside a share from another user and not on read-only storage. It is re-validated at delivery, with a fallback to `/Scans`. |

## App configuration (`IAppConfig`, app `service_accounts`, declared in `ConfigLexicon`)

| Key | Type | Default | Notes |
|---|---|---|---|
| `feature_enabled` | bool | true | Feature switch (US8), shown as `enabled` in the policy API. The key `enabled` is reserved by the app manager for the app's own enabled state. |
| `keep_tokens_when_disabled` | bool | false | Only applies while `feature_enabled=false`. |
| `max_token_lifetime_days` | int | 90 | 7–365. Lowering it queues `ShortenLifetimesJob`. |
| `manager_policy` | string | `everyone` | `everyone` or `groups` |
| `manager_groups` | array | `[]` | Used when the policy is `groups`. |
| `delivery_enabled` | bool | true | |
| `delivery_allowlist` | array | `[]` | Host names or IP/CIDR entries. |
| `delivery_allow_http` | bool | false | |
| `badge_self_edit` | bool | false | |
| `registration_window_hours` | int | 24 | Not exposed in the UI. |

## Entity ↔ requirement map

| Entity | Requirements |
|---|---|
| core flag, `sa_accounts` | FR-001, FR-003, FR-004, FR-026, FR-031–FR-033 |
| `sa_managers` | FR-002, FR-005, FR-034 |
| `oc_authtoken` + `sa_tokens` | FR-008–FR-013, FR-021, FR-022 |
| `sa_pending_secrets` | FR-022 and the "secret waiting for delivery" edge case |
| `sa_pairing_codes` | FR-014–FR-018 |
| `sa_accounts.delivery_*`, `sa_delivery_log` | FR-019–FR-025 |
| `sa_scan_records`, `scans_folder`, `sa_badges` | FR-026–FR-030 |
| app configuration | FR-036, FR-013 |
