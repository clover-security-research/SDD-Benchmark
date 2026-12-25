# Data Model: Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Table names are given without the instance prefix. All names stay within the 63-character limit checked by
`OC\DB\MigrationService`; no `NOT NULL` string column has an empty-string default (Oracle). Timestamps are
Unix seconds in `bigint` columns, as in `authtoken`.

One table is created by a core migration (`core/Migrations`), the others by the app
(`apps/service_accounts/lib/Migration`).

## Overview

```text
users (existing) 1───1 service_accounts (core)  1───1 sa_accounts
                                  │
        ┌──────────────┬──────────┼───────────────┬────────────────┐
        │              │          │               │                │
   sa_managers   sa_pairing_codes │        sa_destinations    (group membership,
                       │          │               │             shares: existing)
                       │     authtoken (existing) │
                       └────── sa_tokens ─────────┤
                                  │               │
                          sa_pending_secrets   sa_delivery_log
                                  │
                          sa_scan_deliveries ──── users (recipient)

sa_delivery_hosts (instance-wide)      sa_badges (per person)      sa_scan_prefs (per person)
```

## Core

### `service_accounts` — marker (spec: *Service account*)

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | Same value as `users.uid` |
| `description` | string(500), nullable | Plain text |

- A row exists **iff** the account is a service account. Read through
  `OCP\ServiceAccount\IServiceAccountRegistry`.
- Removed by a core listener on `UserDeletedEvent`.
- Rules tied to the marker (enforced in core, research R3–R7): empty password; no non-token login; tokens only
  `PERMANENT_TOKEN`, passwordless, with expiry; never admin, sub-admin or delegated admin.

## App `service_accounts`

### `sa_accounts` — management state

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | Service account |
| `created_by` | string(64) | Admin who created or converted it |
| `created_at` | bigint | |
| `converted_at` | bigint, nullable | Set for converted accounts |
| `disabled_by` | string(16), nullable | `manager` or `admin`; NULL while enabled |
| `scan_enabled` | boolean, default false | Scan to me on/off |
| `scan_groups` | text, nullable | JSON list of group ids; NULL = everyone |

Display name and enabled state stay on the user (`IUser`).

**State**: `enabled` → `disabled (by manager)` → `enabled` (manager or admin) ; `enabled` →
`disabled (by admin)` → `enabled` (admin only). Deleting removes every row listed in this document for the
account (FR-048).

### `sa_managers` — *Manager assignment*

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | |
| `service_uid` | string(64), indexed | |
| `manager_type` | string(8) | `user` or `group` |
| `manager_id` | string(64), indexed | uid or gid |

Unique index on (`service_uid`, `manager_type`, `manager_id`).

**Validation**: at least one row of type `user` per account when created, converted or edited; a `user`
manager exists, is enabled, is not a service account and satisfies *Who can be a manager*. Rows of deleted
users and deleted groups are removed by listeners (`UserDeletedEvent`, `GroupDeletedEvent`); if no eligible
manager remains, admins and service-account admins are notified (FR-049).

### `sa_tokens` — *Service token* details

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint, PK | `authtoken.id` |
| `service_uid` | string(64), indexed | Owner; every lookup filters on it |
| `created_by` | string(64), nullable | Manager, or NULL for paired and legacy tokens |
| `created_at` | bigint | Conversion time for legacy credentials |
| `lifetime` | integer | Seconds; used by *Renew* |
| `device_name` | string(128), nullable | Paired tokens |
| `pairing_code_id` | bigint, nullable | Code it came from |
| `last_rotated` | bigint | Creation time until first rotation |
| `last_address` | string(64), nullable | |
| `legacy` | boolean, default false | App password kept by conversion |
| `expiry_notified_at` | bigint, nullable | Reset by *Renew* |

Name, scope, expiry, last use and the secret hash live in `authtoken` (`name`, `scope`, `expires`,
`last_activity`, `token`).

**Validation**: name 1–128 characters; `expires` ≤ now + maximum lifetime at issue and at renewal; scope
validated by `TokenScopes::updateScope()` against the apps enabled for the service account.

**State**: `active` → `expired` (time) → removed after 30 days; `active`/`expired` → `active` by *Renew*
(expiry = now + `lifetime`, capped by the current maximum); any → removed by *Revoke*, account deletion.
Rotation changes the secret and `last_rotated` only.

### `sa_pairing_codes` — *Pairing code*

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | |
| `service_uid` | string(64), indexed | |
| `code_hash` | string(255) | `IHasher` hash; the code is never stored |
| `created_by` | string(64) | |
| `created_at` | bigint | |
| `expires_at` | bigint | created + 7 days |
| `scope` | text, nullable | Scope blob for paired tokens; NULL = full access |
| `max_devices` | integer | 1–50 |
| `devices_paired` | integer, default 0 | |
| `failed_attempts` | integer, default 0 | |
| `attempt_seq` | bigint, default 0 | Incremented first in every attempt to take the row lock |
| `state` | string(16) | `active`, `used_up`, `replaced` |

At most one `active` row per account; creating a code sets earlier active rows to `replaced` in the same
transaction. *Expired* is derived from `expires_at`.

**State**: `active` → `used_up` (5 wrong tries, or `devices_paired` = `max_devices`) ; `active` → `replaced`.
No transition leads back to `active`.

### `sa_destinations` — *Delivery destination*

| Column | Type | Notes |
|---|---|---|
| `service_uid` | string(64), PK | At most one per account |
| `url` | string(2000), nullable | Active destination; NULL if only a pending one exists |
| `set_by` | string(64), nullable | Person who set or approved it |
| `set_at` | bigint, nullable | |
| `pending_url` | string(2000), nullable | Registered by a token, awaiting approval |
| `pending_token_id` | bigint, nullable | Token that registered it |
| `pending_at` | bigint, nullable | |

**Validation**: destination rules of research R11 at save, at approval and at every send.

**State**: none → `active` (set by manager/admin) ; none/active → `pending` alongside (registered by token) ;
`pending` → `active` (approved; replaces the active URL) or dropped (rejected). Any change of the active URL
deletes the account's `sa_pending_secrets`.

### `sa_pending_secrets` — undelivered secret

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | Sent as `rotationId` |
| `token_id` | bigint, unique | One pending rotation per token |
| `service_uid` | string(64), indexed | |
| `secret` | text | New secret encrypted with `ICrypto` |
| `current_hash` | string(200) | `authtoken.token` when the rotation was created |
| `created_at` | bigint | Retry window ends 24 h later |
| `attempts` | integer, default 0 | |
| `next_attempt_at` | bigint, indexed | |

Deleted on successful delivery, after 24 hours, on revoke, on disable, on destination change and on account
deletion (FR-033).

### `sa_delivery_log` — *Delivery attempt*

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | |
| `service_uid` | string(64) | Index on (`service_uid`, `attempted_at`) |
| `token_id` | bigint, nullable | NULL for test deliveries |
| `kind` | string(8) | `rotation` or `test` |
| `attempted_at` | bigint | |
| `host` | string(255) | Destination host and port, not the full URL |
| `status` | integer | HTTP status, or 0 with `error` |
| `error` | string(64), nullable | `timeout`, `blocked_address`, `redirect_refused`, `tls`, `connect` |
| `duration_ms` | integer | |
| `response_excerpt` | text, nullable | ≤ 4096 bytes, secret removed |

Rows are removed after 90 days.

### `sa_delivery_hosts` — *Approved delivery host*

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | |
| `host` | string(255), unique | Lower-case host name or IP literal, optional `:port` |
| `allow_http` | boolean, default false | |
| `added_by` | string(64) | |
| `added_at` | bigint | |

### `sa_scan_deliveries` — *Scan delivery*

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | |
| `token_id` | bigint | Index on (`token_id`, `recipient_uid`, `delivered_at`) |
| `service_uid` | string(64) | |
| `recipient_uid` | string(64), indexed | |
| `file_id` | bigint | |
| `delivered_at` | bigint | |

Rows are the only basis for *recent scans* and *Print again* (15 minutes, newest 5). Removed after 1 day, with
the token, and with the recipient.

### `sa_scan_prefs` — per-person Scan-to-me settings

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | Person |
| `folder_id` | bigint, nullable | File id of the chosen Scans folder; NULL = `/Scans` |
| `opted_out` | boolean, default false | |

### `sa_badges` — *Badge number*

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | Person; never a service account |
| `badge` | string(64), unique | Trimmed; letters, digits, `-`; compared exactly |

## Instance policies (app config, app `service_accounts` unless noted)

| Key | Type | Default | Range |
|---|---|---|---|
| `core` / `service_accounts_enabled` | bool | true | Read by the core registry |
| `max_token_lifetime_days` | int | 90 | 7–365 |
| `manager_groups` | JSON list | `[]` = everyone | Existing groups |
| `delivery_enabled` | bool | true | |
| `scan_to_me_mode` | string | `on` | `on`, `groups`, `off` |
| `scan_to_me_groups` | JSON list | `[]` | Used when mode is `groups` |
| `scan_max_size_mb` | int | 100 | 1–2048 |
| `badge_self_edit` | bool | false | |

The admin page implements `IDelegatedSettings::getAuthorizedAppConfig()` for the keys that service-account
admins may read; writing policies is restricted to instance admins in the controller (FR-006).

## Requirement coverage

| Entity | Requirements |
|---|---|
| `service_accounts`, `sa_accounts` | FR-001–FR-006, FR-047, FR-048, FR-050, FR-051 |
| `sa_managers` | FR-001, FR-007, FR-008, FR-010, FR-049 |
| `sa_tokens` + `authtoken` | FR-013–FR-019, FR-021, FR-052 |
| `sa_pairing_codes` | FR-020–FR-025 |
| `sa_destinations`, `sa_delivery_hosts` | FR-026–FR-029, FR-036 |
| `sa_pending_secrets`, `sa_delivery_log` | FR-030–FR-035, FR-037 |
| `sa_scan_deliveries`, `sa_scan_prefs`, `sa_badges` | FR-038–FR-046 |
| App config | FR-053 |
