# Data Model: Service Accounts

**Feature**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

Table names are without the instance prefix. Times are Unix timestamps in UTC (`bigint`), except where noted. Booleans are nullable with a default, because Oracle does not support non-null booleans. `uid` always means the account ID of a service account (string, 64).

## Core

### `users` (existing), new column

| Column | Type | Notes |
|---|---|---|
| `account_type` | smallint, not null, default 0 | 0 personal, 1 service. Only 0 → 1, by creation or conversion. Never back. |

For type 1, `password` is the empty string.

### `authtoken` (existing), new `type` value 4 (`SERVICE_TOKEN`)

Invariants for type 4:

- `uid` belongs to a service account, and a service account has only tokens of type 4, or 2 (remote wipe pending from before conversion, which cannot sign in).
- `expires` is set. A row without it is rejected.
- `password`, `password_hash` are null.
- Never cached.

### `authtoken_pending` (new)

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint, primary key | `authtoken.id`. At most one pending secret per token. |
| `token` | string 200, unique | SHA-512 hash, as in `authtoken` |
| `private_key`, `public_key` | text | New key pair, encrypted like in `authtoken` |
| `created_at` | bigint | |

Rows without a token are removed by `TokenCleanupJob`.

### User config (existing)

| App / key | Content |
|---|---|
| `core` / `service_account_description` | Description, at most 500 characters |
| `core` / `enabled` | Existing enabled state, reused |
| `service_accounts` / `scans_folder_id` | File ID of the chosen Scans folder, for ordinary users |

## App `service_accounts`

### `svcacc_accounts`

| Column | Type | Notes |
|---|---|---|
| `uid` | string 64, primary key | |
| `origin` | smallint | 0 new, 1 converted |
| `created_by`, `created_at` | string 64, bigint | Who created or converted it |
| `default_scope` | text, null | JSON list of scopes, null = everything the account can reach |
| `disabled_by_admin` | boolean | Only meaningful while the account is disabled |
| `unmanaged_since` | bigint, null | Set once per period, so admins are notified once |
| `scan_enabled` | boolean, default false | |
| `scan_groups` | text, null | JSON list of group IDs. Null = everyone, empty list = nobody |

Deleting a group removes it from `scan_groups`. The list then becomes empty, never null.

### `svcacc_managers`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `uid` | string 64 | Unique with the next two |
| `manager_type` | smallint | 0 user, 1 group |
| `manager_id` | string 64 | Index (`manager_type`, `manager_id`) for "accounts I manage" |
| `added_by`, `added_at` | string 64, bigint | |

Rules: at least one row of type user when saved by a person. Service accounts are refused. New managers must be allowed by policy.

### `svcacc_tokens`

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint, primary key | `authtoken.id` |
| `uid` | string 64, index | |
| `origin` | smallint | 0 issued, 1 paired, 2 carried over |
| `created_by` | string 64, null | Manager, or creator of the pairing code |
| `created_at` | bigint | |
| `lifetime` | int | Seconds, 1 day to the maximum |
| `device_name` | string 128, null | Paired only |
| `pairing_code_id` | bigint, null | |
| `can_deliver` | boolean, default false | Delivery permission. Never set by pairing |
| `last_ip` | string 45, null | |
| `secret_changed_at` | bigint | Creation or last rotation |
| `next_rotation_at` | bigint, null, index | Null when carried over |
| `reminded_expiry` | bigint, null | Expiry for which the reminder was sent |

Name, scope, expiry and last use stay in `authtoken`.

### `svcacc_pairing_codes`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `uid` | string 64, index | |
| `active_uid` | string 64, null, unique | Equals `uid` while active, otherwise null |
| `code_hmac` | string 128 | Keyed with the instance secret |
| `state` | smallint | 0 active, 1 completed, 2 used up, 3 expired, 4 cancelled |
| `scope` | text, null | As `default_scope` |
| `device_limit` | smallint | 1 to 50 |
| `paired` | smallint, default 0 | |
| `wrong_tries` | smallint, default 0 | At most 5, never reset |
| `created_by`, `created_at`, `expires_at` | | 7 days |
| `first_paired_at`, `ended_at` | bigint, null | `ended_at` is used for "three codes in 24 hours" |

### `svcacc_destinations` (approved destinations)

`id`; `host` (string 255, lower case, ASCII, no trailing dot) and `port` (int), unique together; `allow_http` (boolean, default false); `approved_by`, `approved_at`.

### `svcacc_delivery` (delivery setting)

`uid` (primary key); `url` (text, encrypted); `set_by_token_id` (bigint, null) or `set_by_user` (string 64, null), exactly one; `set_at`.

### `svcacc_rotations` (rotation waiting for delivery)

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint, primary key | |
| `uid` | string 64, index | |
| `delivery_id` | string 32 | Same on every retry, sent to the receiver |
| `secret` | text | Encrypted. The row is deleted when delivered or discarded |
| `attempts` | smallint | |
| `started_at`, `next_attempt_at` (index), `give_up_at` | bigint | Give up = start + 24 hours |
| `claimed_until` | bigint, null | Set by conditional update by the worker that sends it |

### `svcacc_delivery_log`

`id`; `uid`; `token_id` (null for tests); `delivery_id`; `is_test`; `created_at` (index with `uid`, and alone for deletion after 30 days); `destination` (string 512, cleaned); `result` (string 32); `http_status` (null); `duration_ms`; `response` (text, null, at most 4 KB, cleaned).

`result`: `delivered`, `http_error`, `timeout`, `tls_error`, `connection_failed`, `destination_refused`, `redirect_refused`.

### `svcacc_visits` and `svcacc_visit_scans`

| `svcacc_visits` | |
|---|---|
| `id` | string 32, primary key, random |
| `token_id`, `uid` | Token and account that started it |
| `recipient` | string 64, index |
| `started_at`, `last_delivery_at` | Open while `last_delivery_at` is less than 15 minutes ago and `ended_at` is null |
| `ended_at` | bigint, null |

| `svcacc_visit_scans` | |
|---|---|
| `id` | string 32, primary key, random |
| `visit_id` | index |
| `file_id`, `etag` | To find the file and see whether it changed. Never returned |
| `name`, `mimetype`, `size`, `created_at` | |

Both are deleted one day after the visit ends.

### `svcacc_badges`

`uid` (string 64, primary key, an ordinary user); `number` (string 64, as entered); `number_normalized` (string 64, unique, trimmed and lower case); `updated_by`, `updated_at`.

### `svcacc_attempts`

`id`; `kind` (smallint: pairing, lookup, test); `subject` (string 64, SHA-256 of address subnet, token or account); `created_at`. Index (`kind`, `subject`, `created_at`). Deleted after one hour.

### `svcacc_counters`

`name` (string 64, primary key), `value` (bigint). Totals only, no identities.

### App config

| Key | Type | Default | Range |
|---|---|---|---|
| `accounts_enabled` | bool | true | |
| `max_token_lifetime_days` | int | 90 | 7 to 365 |
| `manager_policy` | string | `everyone` | `everyone`, `groups` |
| `manager_groups` | array | empty | group IDs, used when the policy is `groups` |
| `delivery_enabled` | bool | true | |

Declared in the app's `ConfigLexicon`. `accounts_enabled` and `enabled` (written by the app manager) are also read by core. With policy `groups` and an empty list nobody qualifies, so deleting the last group never opens the policy to everyone.

## State transitions

**Account**

| From | Event | To | Side effects |
|---|---|---|---|
| enabled | disable by manager or service-account admin | disabled | Cancel active code, end visits, pause delivery |
| enabled | disable by instance admin | disabled by admin | Same |
| disabled | enable by manager or admin | enabled | Delivery continues |
| disabled by admin | enable by instance admin | enabled | Refused for others |
| any | delete by instance admin | gone | All app rows, tokens and pending secrets deleted |

**Token secret**

| State | Event | Result |
|---|---|---|
| one secret | rotation due | Pending secret created. Both valid |
| two secrets | 2xx answer, or first use of new secret | New one only. `secret_changed_at` = now, next rotation in 30 days |
| two secrets | given up, URL changed or removed, approval withdrawn, delivery switched off | Old one only |
| two secrets | self-rotation | Only the integration's new secret |
| any | revoked, or expired | None valid |

Expiry changes only by renewal, or downwards when the maximum is lowered.

**Pairing code**: `active` → `completed` (device limit reached), `used up` (5 wrong tries), `expired` (7 days), `cancelled` (new code, creator lost access, account disabled). All end states are final. *Replace* creates a new row.

## Deletion

| Deleted object | Consequence |
|---|---|
| Service account | `UserDeletedEvent`: all `svcacc_*` rows for `uid`. Tokens by the existing core listener, plus `authtoken_pending` |
| Ordinary user | Manager rows, badge, visits as recipient. Then `ManagerReconciler` |
| Group | Manager rows, entries in `scan_groups` and `manager_groups`. Then `ManagerReconciler` |
| Token | `TokenInvalidatedEvent`: token details, rotation, its visits. A daily job removes rows of tokens deleted by core's bulk cleanup, which sends no event |
