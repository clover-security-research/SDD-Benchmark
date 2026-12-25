# Data Model: Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Table names are given without the instance prefix. Times are Unix timestamps (`bigint`). Names respect the length limits the migration checks enforce (tables ≤ 27, columns and indexes ≤ 30 characters).

## Existing tables used

| Table | Use |
|---|---|
| `users` | The account itself (built-in backend). `password` is the empty string for a service account. |
| `authtoken` | One row per valid token value. Service tokens: `type = 1` (permanent), `password` and `password_hash` empty, `expires` always set, `scope` as written by `TokenScopes`. |
| `group_user` | Group memberships of the account. |
| `authorized_groups` | Delegation of the *Service accounts* admin section (service-account admins). |
| `preferences` | `core/enabled` (account disabled), app user values `scan_folder`, `scan_optout`. |
| `appconfig` | Instance settings of the feature (below). |

## Core table

### `service_accounts`

Marks an account as a service account. Owned by a core migration, read through `OC\User\ServiceAccountRegistry`.

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | Account name. |
| `description` | string(1000), default `''` | Shown in sharing search; plain text. |
| `created_at` | bigint | |
| `converted_at` | bigint, nullable | Set when the account was converted from a personal account. |

Rules: the row is created together with the account (or at conversion) and deleted with it. A uid present here can have no password, no session token and no administrative right.

## App tables (`apps/service_accounts`)

### `svcacct_accounts`

Feature state of one service account.

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | |
| `disabled_by` | string(8), nullable | `manager`, `sa-admin` or `admin` while disabled. Enabling needs a role at least as high as the one that disabled (FR-069). A disable made outside the app (Accounts list, occ) counts as `admin`. |
| `scan_enabled` | boolean, default false | Scan to me on/off (FR-054). |
| `scan_recipient_groups` | text, nullable | JSON list of group ids; null = everyone. |
| `delivery_url` | string(2000), nullable | Confirmed delivery address. |
| `delivery_set_by` | string(64), nullable | Person who set or confirmed it. |
| `delivery_set_at` | bigint, nullable | |
| `pending_url` | string(2000), nullable | Address requested by a token, not yet confirmed (FR-037). |
| `pending_token_id` | bigint, nullable | `svcacct_tokens.id` of the requester. |
| `pending_at` | bigint, nullable | |
| `test_window_start`, `test_count` | bigint, int | Hourly limit for test deliveries (FR-046). |

### `svcacct_managers`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64) | |
| `manager_type` | smallint | 0 = person, 1 = group. |
| `manager_id` | string(64) | uid or group id. |
| `added_by` | string(64) | |
| `added_at` | bigint | |

Indexes: unique (`account_uid`, `manager_type`, `manager_id`); (`manager_type`, `manager_id`) for "accounts I manage".

Rules: at creation and conversion at least one row with `manager_type = 0`. A person counts as manager only while they exist, are enabled, are not a service account and satisfy *Who can be a manager* (checked on every action). Members of a manager group that are service accounts are ignored.

### `svcacct_tokens`

One row per service token (the stable identity of a credential).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | The public token identifier (stable across rotation). |
| `account_uid` | string(64) | |
| `token_id` | bigint, unique | Current `authtoken.id`. |
| `next_token_id` | bigint, nullable, unique | Successor `authtoken.id` during automatic rotation. |
| `created_by` | string(64), nullable | Person; null for paired and legacy tokens. |
| `created_at` | bigint | |
| `lifetime` | int | Seconds; renew sets `expires = now + min(lifetime, max)`. |
| `scan_permission` | boolean, default false | May use Scan to me (FR-055). |
| `device_name` | string(64), nullable | Set for paired tokens. |
| `pairing_code_id` | bigint, nullable | |
| `legacy` | boolean, default false | App password that existed before conversion. |
| `auto_rotate` | boolean, default true | False for legacy tokens and tokens a manager excluded. |
| `last_rotated_at` | bigint | Creation time at first. |
| `last_used_ip` | string(64), nullable | |
| `last_used_ip_at` | bigint, nullable | Throttles the address update. |
| `reminder_sent_for` | bigint, nullable | The `expires` value the seven-day reminder was sent for. |
| `scan_fail_window`, `scan_fail_count` | bigint, int | Failed Scan to me lookups per hour (FR-059). |

Indexes: (`account_uid`).

Name, scope, expiry and last activity are read from `authtoken`; they are not duplicated.

State of a credential:

```text
            issue / pair / convert
                    │
                    ▼
   ┌──────────►  ACTIVE  ──── expiry passes ────►  EXPIRED ── 30 days ──► removed
   │                │  ▲                              │
   │   rotation     │  └────────── renew ─────────────┘
   │   starts       ▼
   │            ROTATING (successor row exists, value awaiting delivery)
   │                │ delivered                 │ 24 h without delivery
   │                ▼                           ▼
   │            HANDOVER (old and new valid)   successor deleted → ACTIVE
   │                │ first use of new value, or 24 h after delivery
   └────────────────┘ old row deleted, successor becomes current

   any state ── revoke ──► removed (authtoken rows, deliveries, scan records)
```

Rules: expiry never moves except by *renew* or by lowering the instance maximum. Renewal applies to the current and the successor row. Self-rotation replaces the value of the row it was called with and changes nothing else.

### `svcacct_pairing_codes`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64) | |
| `code_hash` | string(128) | Keyed hash of account name and code; the code is not stored. |
| `created_by` | string(64) | |
| `created_at`, `expires_at` | bigint | `expires_at = created_at + 7 days`. |
| `max_devices` | smallint | 1–50. |
| `paired_count` | smallint, default 0 | |
| `failed_count` | smallint, default 0 | Includes guesses currently being evaluated. |
| `scope` | text, nullable | Scope blob for resulting tokens; null = everything. |
| `scan_permission` | boolean, default false | |
| `state` | smallint | 0 active, 1 used up, 2 cancelled. |

Index: (`account_uid`, `state`).

Rules: `failed_count ≤ 5` and `paired_count ≤ max_devices` are guaranteed by conditional updates (research R8). Expired is derived from `expires_at`. At most one active code per account; *Replace* copies `max_devices`, `scope`, `scan_permission` into a new code.

### `svcacct_deliveries`

A new token value on its way to the delivery address.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `token_ref` | bigint | `svcacct_tokens.id`. |
| `account_uid` | string(64) | |
| `url` | string(2000) | Address the value is meant for; a changed address discards the row (FR-049). |
| `secret` | text, nullable | New value, encrypted; set to null when delivered or discarded (FR-045). |
| `state` | smallint | 0 pending, 1 delivered, 2 discarded. |
| `created_at` | bigint | Start of the 24-hour retry period. |
| `attempts` | int | |
| `next_attempt_at` | bigint | |
| `claimed_until` | bigint, default 0 | Prevents two workers sending the same row. |
| `delivered_at` | bigint, nullable | Start of the 24-hour hand-over period. |

Indexes: (`state`, `next_attempt_at`); (`token_ref`).

### `svcacct_delivery_log`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `account_uid` | string(64) | |
| `token_ref` | bigint, nullable | Null for test deliveries. |
| `kind` | smallint | 0 rotation, 1 test. |
| `attempted_at` | bigint | |
| `url` | string(2000) | |
| `status` | int | HTTP status; 0 for connection errors and refused addresses. |
| `error` | string(255), nullable | Short reason when there was no answer. |
| `duration_ms` | int | |
| `excerpt` | text, nullable | At most 4 KB, credential values removed. Managers and admins only. |

Index: (`account_uid`, `attempted_at`). Rows are removed after 30 days.

### `svcacct_scans`

Which token delivered which file to whom; the only source for recent scans and *Print again*.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `token_ref` | bigint | `svcacct_tokens.id`. |
| `account_uid` | string(64) | |
| `recipient_uid` | string(64) | |
| `file_id` | bigint | |
| `file_name` | string(255) | Stored name returned to the device. |
| `created_at` | bigint | |

Index: (`token_ref`, `recipient_uid`, `created_at`). Rows are removed after one day; they are only read within 30 minutes.

### `svcacct_badges`

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | |
| `badge` | string(64) | As entered, for display to the person and admins. |
| `badge_norm` | string(64), unique | Trimmed, lower-cased; used for lookup and uniqueness. |
| `updated_by` | string(64) | |
| `updated_at` | bigint | |

Rules: 1–64 characters from letters, digits, `-`, `_`, `.`. Only personal accounts can have one. A duplicate is refused by the unique index.

## Instance settings (`appconfig`, app `service_accounts`)

| Key | Default | Who may change |
|---|---|---|
| `enabled` | true | instance admin |
| `max_token_lifetime_days` | 90 (7–365) | instance admin, service-account admin |
| `manager_groups` | empty = everyone | instance admin, service-account admin |
| `delivery_enabled` | true | instance admin |
| `approved_destinations` | empty list of `{scheme, host, port}` | instance admin |
| `scan_max_size_mb` | 100 | instance admin, service-account admin |
| `badge_self_edit` | false | instance admin, service-account admin |

Lowering `max_token_lifetime_days` sets `authtoken.expires = now + new maximum` for every service-account token that would expire later (FR-026).

## Per-person values (`preferences`, app `service_accounts`)

| Key | Default | Notes |
|---|---|---|
| `scan_folder` | `/Scans` | Path inside the person's own storage, validated on save and at delivery. |
| `scan_optout` | `false` | Person does not receive scans. |

## Deletion and clean-up

| Event | Effect |
|---|---|
| Service account deleted (`UserDeletedEvent`) | Rows in all `svcacct_*` tables for the account and its `service_accounts` row are deleted; auth tokens are removed by the existing token clean-up listener. |
| Person deleted | Their `svcacct_managers` rows, badge and scan records are deleted; accounts left without a person as manager trigger a notification to admins and service-account admins. |
| Group deleted | `svcacct_managers` rows for the group are deleted; group ids are dropped from `scan_recipient_groups` and `manager_groups`. |
| Daily job | Removes tokens expired for more than 30 days, delivery-log rows older than 30 days, old scan records, finished deliveries. |
