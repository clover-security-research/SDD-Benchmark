# Data Model: Service Accounts

Reasons for each choice are in [research.md](./research.md). Times are Unix seconds (bigint). Tables use the instance prefix. "Unique" means a database constraint.

## Core changes

| Where | Change |
|---|---|
| `users` | New nullable `account_type` smallint, default 0. 0 or null = person, 1 = service |
| `authtoken` | No schema change. New type value `4` (`SERVICE_TOKEN`) with `expires` always set and `password`, `password_hash`, `private_key`, `public_key` null |
| `preferences` | `core` / `service_account_description`, at most 500 characters |

`account_type` changes only from 0 to 1. There is no way back.

## App tables

### `sa_accounts`: one per service account

| Column | Type | Notes |
|---|---|---|
| `uid` | string 64 | Primary key |
| `default_scope` | text, null | JSON scopes; null = everything |
| `disabled_by_role` | string 16, null | `manager` or `admin`; null when enabled |
| `delivery_url` | text, null | Encrypted, as it may contain credentials |
| `delivery_changed_by`, `delivery_changed_at` | string 80, bigint, null | `user:<uid>` or `token:<id>` |
| `scan_enabled` | boolean | Default false |
| `scan_groups` | text, null | JSON group ids; null = everyone |
| `created_by`, `created_at`, `converted_at` | | `converted_at` null if created directly |

The enabled state itself stays in the platform's user setting. A disable from `occ` or the Accounts list is recorded as `admin`.

### `sa_managers`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | Primary key |
| `uid` | string 64 | Service account |
| `manager_type` | string 8 | `user` or `group` |
| `manager_id` | string 64 | Index (`manager_type`, `manager_id`) |

- Unique: (`uid`, `manager_type`, `manager_id`).
- At least one `user` row, except after that user was deleted.
- Eligible manager: enabled person, not a service account, named or in a named group, and allowed by the manager policy *now*.

### `sa_tokens`: metadata of a service token

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint | Primary key = `authtoken.id` |
| `uid` | string 64 | Index |
| `origin` | string 10 | `issued`, `paired`, `converted` |
| `device_name` | string 64, null | Paired tokens only |
| `created_by`, `created_at` | | For paired tokens, the creator of the code |
| `lifetime` | integer | Seconds; used by *Renew* |
| `can_manage_delivery` | boolean | Default false; always false for `paired` |
| `secret_changed_at` | bigint | Index; drives rotation |
| `rotation_failed_at` | bigint, null | When a rotation was given up after 24 hours; the next automatic one waits 30 days from here. Null after a successful change |
| `remind_at` | bigint, null | Index; null once sent |
| `last_address` | string 45, null | Updated with the last activity, at most once a minute |

Name, scope, expiry and last use stay in `authtoken`.

- Expiry ≤ now + maximum lifetime when issued, renewed, converted or when the maximum is lowered.
- `remind_at` = expiry − 7 days, or expiry − lifetime/2 if the lifetime is under 14 days. Recalculated whenever the expiry changes.
- Rotation changes `secret_changed_at` only, never the expiry.

```text
active ──expiry passes──► expired ──30 days──► deleted
  ▲                          │
  └────── Renew (person) ────┘
active or expired ──Revoke──► deleted
```

"Blocked" (account disabled, feature off) is evaluated on each request and not stored.

### `sa_pending_secrets`: at most one per token

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint | Primary key |
| `secret` | text | Encrypted with `ICrypto` |
| `secret_hash` | string 200 | Unique |
| `base_hash` | string 200 | Hash of the secret being replaced |
| `created_at`, `attempts`, `next_attempt_at` | | Index on `next_attempt_at` |
| `claimed_until` | bigint, null | Prevents double sending |

```text
none ──30 days old / Try again──► pending ──2xx or first use──► promoted, row deleted
                                     ├──24 h without success──► discarded, managers notified
                                     └──self-rotation, revoke, disable, URL removed──► discarded
```

Promotion only succeeds while `authtoken.token = base_hash`. When an account is disabled or a token revoked, the row is deleted; the current secret is untouched but blocked or gone.

### `sa_pairing_codes`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | Primary key |
| `uid` | string 64 | Index |
| `active_uid` | string 64, null | **Unique.** Equals `uid` while active, else null. Enforces one active code per account |
| `code_hmac` | string 128 | Never the code |
| `scope` | text, null | |
| `created_by`, `created_at`, `expires_at` | | 7 days |
| `max_devices`, `paired_count`, `wrong_tries` | integer | 1 to 50; up to `max_devices`; up to 5 |
| `state` | string 10 | See below |

`active` → `completed` (all devices paired), `used_up` (5 wrong tries), `expired` or `cancelled`. All are final. *Replace* creates a new row with the same settings. A code whose creator is no longer eligible is refused although its row may still say `active`; a job cancels it.

### `sa_deliveries`: delivery log

`id`, `uid` (index), `token_id` (null for tests), `kind` (`rotation`, `test`), `created_at` (index), `url` (without user info and query values), `status` (HTTP code or null), `error` (fixed reason code), `duration_ms`, `response` (≤ 4 KB, secrets removed). Deleted after 90 days.

### `sa_destinations`: approved internal destinations

`id`, `scheme`, `host` (lower case, ASCII form), `port`, `allow_unencrypted`, `created_by`, `created_at`. Unique: (`scheme`, `host`, `port`). `http` requires `allow_unencrypted`.

### `sa_failures`: failure counters

`id`, `kind`, `subject`, `created_at`. Index (`kind`, `subject`, `created_at`). Deleted after a day.

| Kind | Subject | Limit |
|---|---|---|
| `pair` | Subnet | 20 failures per hour |
| `lookup` | Token id | 10 refused lookups per 10 minutes |
| `test` | Account | 10 test deliveries per hour (every test counts) |

### `sa_visits`: at most one per token

`token_id` (primary key), `visit_id` (32 random characters, unique), `person_uid` (index), `last_activity`. A visit is current while `last_activity` is less than 5 minutes ago. Identifying anyone replaces the row.

### `sa_scans`

`id` (primary key), `visit_id` (index), `file_id`, `path`, `delivered_at`. Deleted with the visit. A scan is readable only while the file is still at `path` in the person's files with the same `file_id`.

### `sa_badges`

`uid` (primary key), `badge_number` (string 64, **unique**). Trimmed and lower-cased; leading zeros are kept.

## Settings

**Instance** (app `service_accounts`, declared in a `ConfigLexicon`)

| Key | Default | Rule |
|---|---|---|
| `feature_enabled` | true | |
| `max_token_lifetime_days` | 90 | 7 to 365. Lowering shortens tokens and reminders in the same transaction |
| `manager_groups` | empty | Empty = everyone |
| `delivery_enabled`, `scan_enabled` | true | |

**Person** (user config)

| Key | Default | Rule |
|---|---|---|
| `scan_folder` | `/Scans` | Path and file id. Must be a folder the person owns, in their own storage |
| `receive_scans` | true | |

## What is removed when

| Event | Removed or changed |
|---|---|
| Token revoked (`TokenInvalidatedEvent`) | `sa_tokens`, pending secret, visit and scans |
| Account disabled | Pending secrets, active code cancelled, visits |
| Service account deleted | All rows of the account, including the delivery log |
| Manager's account deleted | Their `sa_managers` rows; admins notified if nobody eligible is left |
| Group deleted | Its rows in `sa_managers`, `scan_groups`, `manager_groups`. If the last group in a list goes, the list stays restricted to nobody rather than opening to everyone |
| Person deleted | `sa_badges`, visits, preferences |
| Delivery turned off or URL removed | Pending secrets; current secrets keep working |
| Feature turned off | Nothing deleted; pending secrets are kept but not sent |
