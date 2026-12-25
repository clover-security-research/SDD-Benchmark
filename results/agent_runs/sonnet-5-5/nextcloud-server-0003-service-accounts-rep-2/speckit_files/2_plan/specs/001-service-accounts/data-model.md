# Data Model: Service Accounts

Tables are created by `apps/service_accounts/lib/Migration/Version1000Date20261224000000.php`. Names keep the `sa_` prefix. `authtoken`, `users`, `groups` and `accounts_data` are existing tables and are not altered.

## Existing data used

| Data | Where | Use |
|---|---|---|
| Service flag | user pref `core` / `service_account` (`1`) | Marks the account. Read by core login paths. |
| Disabled flag | user pref `core` / `service_account_disabled` (`1`) | Rejects every token of the account. |
| Tokens | `authtoken` (`PERMANENT_TOKEN`, `expires`, `scope`, `last_activity`) | The credential. |
| Scans folder | user pref `files` / `scans_folder` | Per person. Absent means `/Scans`. |
| Badge number | `accounts_data` (`name = badge_number`) | New profile property. Unique. |
| Policy | app config `service_accounts` | See *Instance policy*. |

## sa_accounts

Per service account.

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | The `users.uid`. |
| `description` | string(512) | Shown in sharing search. |
| `created_by` | string(64) | uid of the creating admin. |
| `created_at` | bigint | |
| `converted` | bool | True for in-place conversion (metric). |
| `scan_enabled` | bool, default false | Scan to me. |
| `scan_groups` | text (JSON list), null | Null means everyone. |
| `default_scope` | text (JSON), null | Scope for paired tokens. Null means full access. |

Validation:
- The account name must not collide with an existing user or group id (the user manager's `userExists` plus the group manager's `groupExists`).
- Display name 1–64 characters.
- Description up to 512 characters.

State: `enabled` and `disabled` (the preference above). Deletion cascades to every `sa_*` row keyed by `uid`.

## sa_managers

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, autoincrement, PK | |
| `account_uid` | string(64), index | |
| `manager_type` | smallint | 0 user, 1 group |
| `manager_id` | string(64) | uid or gid |

Unique `(account_uid, manager_type, manager_id)`.

Validation:
- At least one row with `manager_type = 0` per account (FR-001). Removing the last user is refused. A user deletion that leaves none raises an admin notification instead (FR-033).
- A new manager must not be an administrator, and must satisfy the "who can be a manager" policy.
- Existing managers who fall outside a later policy stay.

## sa_token_meta

One row per service token (and per converted legacy credential).

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint, PK | `authtoken.id` |
| `account_uid` | string(64), index | |
| `created_by` | string(64) | Person, `pairing`, or `integration`. |
| `device_name` | string(128), null | Paired tokens. |
| `pairing_code_id` | bigint, null | |
| `lifetime_seconds` | int | Used by renew and rotation. |
| `last_confirmed_at` | bigint | Last time a person issued, renewed or paired it (FR-016). |
| `last_rotated_at` | bigint | |
| `notified_expiry` | bigint, null | Expiry already reminded. |
| `legacy` | bool | Converted app password. |
| `superseded_token_id` | bigint, null | Old token awaiting delivery cut-over. |
| `ip` | string(64), null | Only if core does not already store it. |

Rules:
- Expiry is always at most `last_confirmed_at + max_lifetime`.
- Renew sets `expires = min(now + lifetime_seconds, last_confirmed_at' + max)`, where a manager renewal sets `last_confirmed_at = now`.
- Rotation (scheduled or self-service) never moves `last_confirmed_at`.
- When the `authtoken` row is deleted, an `OCP\Authentication\Token\...` token-removed listener or the cleanup job deletes the meta row.

## sa_pairing_codes

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, autoincrement, PK | |
| `account_uid` | string(64), index | |
| `code_hash` | string(255) | `IHasher` hash. The code is never stored. |
| `devices_allowed` | smallint | 1–50 |
| `devices_paired` | smallint | |
| `failed_attempts` | smallint | |
| `state` | string(16) | `active`, `used_up`, `replaced` (`expired` is derived from `expires_at`). |
| `expires_at` | bigint | Created plus 7 days. |
| `created_by`, `created_at` | | |

State transitions:

```text
active --5 wrong tries--> used_up        (managers notified)
active --devices_paired == devices_allowed--> used_up
active --expires_at passes--> expired     (derived)
active|used_up|expired --replace--> replaced   (new active row, same devices_allowed)
```

Invariants (enforced by conditional `UPDATE`s, see research R6): `failed_attempts <= 5` and `devices_paired <= devices_allowed`. At most one `active` code per account is the one verified, and the newest non-replaced row wins.

## sa_delivery_config

| Column | Type | Notes |
|---|---|---|
| `account_uid` | string(64), PK | At most one URL per account. |
| `url` | string(2048) | |
| `set_by_type` | smallint | 0 manager/admin, 1 integration |
| `set_by` | string(64) | uid, or token id for integrations |
| `set_at` | bigint | |

Rules:
- The URL must pass `DeliveryUrlValidator` (scheme, allow-list).
- An integration may set it only if no row exists. Every change notifies managers.

## sa_deliveries

A pending or finished secret hand-over.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64), index | |
| `new_token_id` | bigint | |
| `old_token_id` | bigint, null | Removed on success. |
| `secret_enc` | text, null | `ICrypto` ciphertext. Set to null once delivered or abandoned. |
| `state` | string(16) | `pending`, `delivered`, `abandoned` |
| `attempts` | smallint | |
| `next_attempt_at` | bigint | |
| `created_at`, `finished_at` | bigint | |

```text
pending --any 2xx--> delivered    (old token deleted, secret_enc nulled)
pending --24 h without 2xx--> abandoned   (secret_enc nulled, managers notified)
```

## sa_delivery_log

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64), index | |
| `delivery_id` | bigint, null | Null for test deliveries. |
| `token_id` | bigint, null | Reference only, never the secret. |
| `url` | string(2048) | |
| `status` | int | HTTP status, or 0 for network error. |
| `duration_ms` | int | |
| `excerpt` | string(4096) | First 4 KB, secret masked. |
| `created_at` | bigint | |

Retention: the cleanup job deletes rows older than 90 days.

## sa_scan_deliveries

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64) | |
| `recipient_uid` | string(64) | |
| `file_id` | bigint | |
| `created_at` | bigint | |

Index `(account_uid, recipient_uid, created_at)`. Reads select the 5 newest rows whose `file_id` still resolves inside the recipient's files. Rows are deleted when the file is deleted (node-deleted listener).

## sa_metrics

Monotonic counters for values that cannot be derived: `reprints`, `auto_rotations`, `scan_deliveries`. Columns: `name` (PK), `value`, `updated_at`.

## Instance policy (app config `service_accounts`)

| Key | Default | Validation |
|---|---|---|
| `enabled` | `yes` | |
| `max_token_lifetime_days` | 90 | 7–365 |
| `manager_groups` | `[]` (everyone) | existing group ids |
| `delivery_enabled` | `yes` | |
| `internal_delivery_hosts` | `[]` | host names or CIDR, one per entry |

## Relationships

```text
users 1—1 sa_accounts 1—* sa_managers
                      1—* sa_token_meta —1 authtoken
                      1—* sa_pairing_codes
                      1—0..1 sa_delivery_config
                      1—* sa_deliveries —* sa_delivery_log
                      1—* sa_scan_deliveries —1 filecache (file_id)
```
