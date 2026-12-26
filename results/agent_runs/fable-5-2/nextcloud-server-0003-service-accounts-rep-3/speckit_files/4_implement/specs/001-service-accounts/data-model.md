# Phase 1 Data Model: Service Accounts

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Date**: 2026-12-26

Table names are given without the `oc_` prefix and stay within the 27-character limit enforced by `OC\DB\MigrationService`. All timestamps are Unix seconds (`bigint`). All app tables are created by one migration in `apps/service_accounts/lib/Migration/`. Entities extend `OCP\AppFramework\Db\Entity` with `QBMapper` mappers.

## Overview

```text
users (existing) ──1:1── core user config: service_account, service_account_description
   │
   ├─1:1── svcacct_accounts          (state the app adds to the account)
   ├─1:n── svcacct_managers          (user or group assignments)
   ├─1:n── authtoken (existing) ─1:1─ svcacct_tokens ─0:1─ svcacct_pending
   ├─1:n── svcacct_pairing           (at most one active)
   ├─1:1── svcacct_delivery
   ├─1:n── svcacct_dlv_log
   └─1:n── svcacct_scans ──n:1── recipient (user), file
```

## Existing storage that is reused

| Storage | Use |
|---|---|
| `users`, `group_user` | The account itself and its group memberships. Created through `IUserManager`; only the `OC\User\Database` backend. |
| user config `core` / `enabled` | Enabled state (existing). |
| `authtoken` | Every service token. `uid`, `name`, `token` (hash), `type = PERMANENT_TOKEN`, `scope`, `expires`, `last_activity`. `password` and `password_hash` are always null. |
| `accounts`, `accounts_data` | Badge number as account property `badge_number`. |
| `authorized_groups` | Delegation of the *Service accounts* admin section. |

## New core values

| Key | Type | Meaning |
|---|---|---|
| user config `core` / `service_account` | bool | Marks the account. Written once; never unset. |
| user config `core` / `service_account_description` | string ≤ 255 | Description, shown in sharing search and the Accounts list. |
| app config `core` / `badge_number_admin_managed` | bool, default false | Only admins may edit badge numbers. |
| system config `token_auth_expired_service_token_retention` | int seconds, default 30 days | How long an expired service token is kept (renewable) before removal. |

## App tables

### `svcacct_accounts` — Service account

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | Account name. |
| `created_by` | string(64) | Acting admin; for conversion, the converting admin. |
| `created_at` | bigint | |
| `converted_at` | bigint, null | Set when the account was converted from a personal account. |
| `disabled_by` | string(16), null | `manager` or `admin`; null while enabled. |
| `default_scope` | text, null | Scope preselected for pairing codes; null = everything the account can reach. |
| `scan_enabled` | boolean, default false | Scan to me on or off. |
| `scan_groups` | text, null | JSON list of group ids; null = everyone. |

Rules: the row exists exactly when the core marker is set. Display name and description are not stored here (display name: user backend; description: core user config). `disabled_by = admin` can be cleared only by an instance admin (FR-064).

State: `enabled` ⇄ `disabled(manager)` by managers and instance admins; `enabled` → `disabled(admin)` by instance admins; `disabled(admin)` → `enabled` by instance admins only. Deletion is terminal and removes every row below.

### `svcacct_managers` — Manager assignment

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64), index | |
| `manager_type` | smallint | 0 = user, 1 = group. |
| `manager_id` | string(64) | User id or group id. |
| `added_by` | string(64) | |
| `added_at` | bigint | |

Unique: (`account_uid`, `manager_type`, `manager_id`). Index: (`manager_type`, `manager_id`) for "accounts I manage".

Rules: at least one row with `manager_type = 0` per account at all times; a change that would remove the last one is refused (FR-001, FR-066). A user row must name an existing, enabled account that is not a service account and that satisfies the "who can be a manager" policy at the time of the change (FR-005, FR-007). Group rows grant rights to members who are persons; service accounts in the group gain nothing. When a manager's account is deleted its rows are removed; if no user row remains, admins and service-account admins are notified.

### `svcacct_tokens` — Service token metadata

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint, PK | Id of the `authtoken` row. |
| `account_uid` | string(64), index | Must equal `authtoken.uid`; checked on every operation. |
| `created_by` | string(64), null | Person who issued it; null for paired and carried-over tokens. |
| `created_at` | bigint | |
| `lifetime` | int | Seconds chosen at issue; renewal reuses it, capped by the current maximum. |
| `device_name` | string(64), null | For paired tokens. |
| `pairing_id` | bigint, null | Code that produced the token. |
| `carried_over` | boolean, default false | App password that existed before conversion. |
| `last_rotated_at` | bigint, null | Self or automatic rotation. |
| `last_ip` | string(64), null | From `TokenActivityUpdatedEvent`. |
| `reminded_expires` | bigint, null | Expiry value for which the 7-day reminder was sent; prevents repeats. |

Derived for display: name, scope, expires at and last used come from `authtoken`. State: `active` (not expired), `expired` (expired, still renewable), then removed by core after the retention period. Revoked tokens are deleted at once together with this row and any pending delivery.

Rules: expiry ≤ now + maximum lifetime at issue, at renewal and after a policy reduction (FR-020, FR-024, FR-075). Rotation never changes expiry (FR-027). Name ≤ 128 characters.

### `svcacct_pairing` — Pairing code

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64), index | |
| `code_hmac` | string(64) | HMAC of the code with the instance secret. The code itself is never stored. |
| `created_by` | string(64) | |
| `created_at` | bigint | |
| `expires_at` | bigint | Creation + 7 days. |
| `scope` | text, null | Scope paired tokens receive; null = everything. |
| `max_devices` | smallint | 1–50, default 1. |
| `devices_paired` | smallint, default 0 | |
| `failed_tries` | smallint, default 0 | 0–5. |
| `state` | smallint | 0 active, 1 completed, 2 used up by wrong tries, 3 replaced, 4 cancelled. Expired is derived from `expires_at`. |

Transitions (all inside the row-locked transaction of R10): `active` → `completed` when `devices_paired = max_devices`; `active` → `used up` when `failed_tries = 5`; `active` → `replaced` when a new code is created for the account; `active` → `cancelled` by a manager. No transition leaves a non-active state. At most one `active` row per account. Rows are removed 30 days after leaving `active` and on account deletion.

### `svcacct_delivery` — Delivery setting

| Column | Type | Notes |
|---|---|---|
| `account_uid` | string(64), PK | |
| `url` | string(2000), null | Confirmed URL. |
| `set_by` | string(64), null | Person who set or confirmed it. |
| `set_at` | bigint, null | |
| `proposed_url` | string(2000), null | Pending proposal from a token. |
| `proposed_by_token` | bigint, null | Token id that proposed it. |
| `proposed_at` | bigint, null | |

Rules: both URLs pass the destination rule of R11 when stored. A proposal never changes `url`; confirming copies it to `url` and clears the proposal; rejecting clears it. Changing or removing `url` deletes the account's pending deliveries. Nothing is ever sent to `proposed_url`.

### `svcacct_pending` — Pending delivery

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint, PK | One pending secret per token. |
| `account_uid` | string(64), index | |
| `secret_enc` | text | New secret, encrypted with `ICrypto`. |
| `base_hash` | string(128) | `authtoken.token` when the row was created; a mismatch at delivery means the token was rotated meanwhile and the row is dropped. |
| `created_at` | bigint | Start of the 24-hour window. |
| `attempts` | smallint, default 0 | |
| `next_attempt_at` | bigint, index | |
| `claimed_until` | bigint, null | Worker claim, set with a guarded update. |

Removed on: successful delivery, 24 hours without success, token revoked, token self-rotated, account disabled or deleted, delivery URL changed or removed, delivery or feature switched off.

### `svcacct_dlv_log` — Delivery log entry

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64) | Index (`account_uid`, `created_at`). |
| `token_id` | bigint, null | Null for test deliveries. |
| `kind` | smallint | 0 rotation, 1 test. |
| `created_at` | bigint | |
| `url` | string(2000) | URL of the attempt. |
| `status` | smallint, null | HTTP status of the final hop; null if no response. |
| `error` | string(64), null | Short error class: `timeout`, `connect`, `tls`, `destination_refused`, `redirect_refused`, `too_many_redirects`. |
| `duration_ms` | int | |
| `excerpt` | text, null | First 4 KB of the response body, secret masked. |

Kept 90 days; removed with the account.

### `svcacct_scans` — Scan delivery record

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | The only identifier a device may use for *Print again*. |
| `account_uid` | string(64) | |
| `token_id` | bigint | Token that delivered the scan. Index (`token_id`, `recipient_uid`, `created_at`). |
| `recipient_uid` | string(64) | |
| `file_id` | bigint | |
| `file_name` | string(250) | Name as stored. |
| `size` | bigint | |
| `created_at` | bigint | |

Rules: a row is usable only by the same `token_id`, for the same recipient, within 30 minutes of `created_at`, and only the 5 newest are listed. Rows older than 24 hours are removed by the daily job (they are kept that long for troubleshooting only and are not reachable by devices after 30 minutes). Removed with the account and with the recipient.

## User-level values

| Storage | Value | Rules |
|---|---|---|
| user config `service_accounts` / `scans_folder` | Path inside the person's files, default `/Scans` | Must resolve to a folder in the person's home storage that they own; shared and external mounts are refused at save and at delivery (FR-059). |
| account property `badge_number` | 1–32 characters `[A-Za-z0-9._-]`, compared case-insensitively | Unique on the instance; private by default; editable by the person unless admin-managed, and by admins (FR-060). |

## Instance policies (app config `service_accounts`)

| Key | Type | Default | Range / rule |
|---|---|---|---|
| `feature_enabled` | bool | true | Feature switch (FR-076). Not named `enabled`, because the app manager stores the enabled state of the app under that key. |
| `max_token_lifetime_days` | int | 90 | 7–365; lowering shortens existing expiries (FR-075). |
| `manager_groups` | JSON list | `[]` | Empty = everyone may be a manager. |
| `delivery_enabled` | bool | true | Off: no URL can be set, nothing rotates or is delivered (FR-052). |
| `delivery_allowed_hosts` | JSON list of `host:port` | `[]` | Lower-case host, explicit port; exact match. |
| `scan_max_size_mb` | int | 100 | 1–2048. |
| `scan_formats` | JSON list | `["pdf","jpeg","png","tiff"]` | Subset of the four supported signatures. |

## Token scopes

| Scope | Opens |
|---|---|
| `service_accounts:self:manage` | Self-service: own account details, delivery log, propose delivery URL, test delivery. |
| `service_accounts:scan:deliver` | Scan to me: upload, recent scans, download, thumbnail. |

A token without a `scopes` key (*Everything this account can reach*) holds both.

## Deletion cascade

| Trigger | Removed |
|---|---|
| Service account deleted (`UserDeletedEvent`) | Rows in all eight app tables for that `account_uid`; its `authtoken` rows (existing core listener); core user config. Files follow the normal account-deletion rules. |
| Manager's account deleted | Their `svcacct_managers` rows; `svcacct_scans` rows where they are the recipient. Notification if an account is left without an individual manager. |
| Group deleted | `svcacct_managers` rows naming it; removed from `scan_groups` and `manager_groups`. |
| Token revoked or removed by core | `svcacct_tokens`, `svcacct_pending`, `svcacct_scans` rows of that token. |
