# Data Model: Service Accounts

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Table names are shown without prefix. Times are Unix timestamps (`bigint`). `uid` and `gid` are `varchar(64)`. New entities use the attribute-based ORM (`OCP\AppFramework\ORM`), as `apps/oauth2` does; statements that depend on affected rows use the query builder.

## Overview

```text
service_accounts 1──* service_tokens 1──1 authtoken (existing)
       │ 1──* sa_managers
       │ 1──* sa_pairing_codes 1──* service_tokens
       │ 1──0..1 sa_delivery
       │ 1──* sa_delivery_log
service_tokens 1──* sa_scan_visits 1──* sa_scan_files
users/LDAP/... 1──0..1 badge_numbers
```

Core migrations create `service_accounts`, `service_tokens` and `badge_numbers`. The app creates the `sa_*` tables.

## service_accounts (core)

Backing table of the user backend. A row here *is* the account type.

| Field | Type | Rules |
|---|---|---|
| `uid` | PK | Normal account-name rules; unused in all backends |
| `uid_lower` | unique | Case-insensitive lookup |
| `displayname` | varchar(64) | Required, not blank |
| `description` | varchar(1000) | Visible to other users |
| `created_at`, `created_by` | bigint, uid nullable | Null creator for command line |
| `converted_at` | bigint nullable | Set by conversion |
| `disabled_by_admin` | bool | Blocks re-enabling by managers |
| `pairing_scope` | text nullable | Scope for paired devices; null means everything |
| `scan_enabled` | bool, default false | |
| `scan_groups` | text nullable | JSON list of gids; null means everyone |

The enabled state stays in the existing preference `core/enabled`. A listener on the account's `enabled` change sets `disabled_by_admin` when the actor is an instance admin or the command line.

If every group in `scan_groups` is deleted, nobody is allowed; the list never falls back to everyone.

### States

```text
            disable (manager)            enable (manager, instance admin)
enabled ───────────────────▶ disabled ───────────────────────────────────▶ enabled
   │        disable (instance admin)             enable (instance admin only)
   └───────────────────────▶ disabled_by_admin ──────────────────────────▶ enabled
```

Disabling ends the active pairing code, discards pending secrets and ends visits. Tokens are only blocked and resume when enabled.

## service_tokens (core)

Companion of `authtoken`. Every token of a service account has exactly one row; `authtoken` keeps name, scope, secret hash, `expires` and `last_activity`.

| Field | Type | Rules |
|---|---|---|
| `token_id` | PK | `authtoken.id` |
| `uid` | index | |
| `created_at`, `created_by` | bigint, uid nullable | Creator null for paired and carried-over tokens |
| `lifetime` | int, seconds | > 0, at most the maximum when issued |
| `last_rotated_at` | bigint | Starts as creation time |
| `last_address` | varchar(45) nullable | Written only when it changes |
| `device_name` | varchar(128) nullable | |
| `pairing_code_id` | bigint nullable | |
| `carried_over` | bool | From conversion |
| `server_rotation` | bool | Default true; false when carried over |
| `reminded_at` | bigint nullable | Cleared on renewal |
| `pending_hash` | varchar(128) nullable, unique | Lookup of the second secret |
| `pending_secret` | text nullable | Encrypted; erased on promotion or discard |
| `pending_since` | bigint nullable | Start of the 24-hour window |
| `next_attempt_at` | bigint nullable, index | |
| `attempts` | smallint | |
| `claimed_until` | bigint nullable | Lease of a delivery job |
| `rotate_after` | bigint nullable | Earliest next rotation after a failed one |

### Rules

- `authtoken.expires` is never null or 0 for a service account.
- On issue: `now < expires <= now + maximum`.
- Renewal: `expires = now + min(lifetime, maximum)`; `lifetime` is unchanged; `reminded_at` cleared. Allowed until 30 days after expiry.
- Lowering the maximum: `expires = min(expires, now + maximum)` for all service tokens.
- Reminder due at `expires - 7 days`, or at half the lifetime if the lifetime is under 14 days.
- Rotation due when `last_rotated_at + 30 days <= now`, not expired, `server_rotation`, account enabled, delivery on and an effective URL present, `rotate_after` passed.

### Secret states

```text
single ──rotation due──▶ pending ──2xx or first use──▶ single (new secret)
                            │
                            ├──24 h of failures──▶ single (old secret, retry in 24 h)
                            ├──URL removed, delivery off, account disabled──▶ single (old secret)
                            ├──self-rotation──▶ single (integration's secret)
                            └──revoked──▶ gone
```

Promotion updates `authtoken` only where the old hash still matches and `pending_hash` is unchanged. Zero affected rows means someone else changed the token, and the result is dropped.

### Token states

`active` → `expired` (refused, renewable) → removed 30 days later; `revoked` removes both rows at once. Rows without an `authtoken` partner are purged by the cleanup job.

## badge_numbers (core)

| Field | Type | Rules |
|---|---|---|
| `uid` | PK | A person, never a service account |
| `badge_number` | varchar(64) | As entered, trimmed, not empty |
| `badge_lower` | varchar(64), unique | Lookup and uniqueness |

Deleted with the account.

## sa_managers

| Field | Type | Rules |
|---|---|---|
| `id` | PK | |
| `account_uid` | index | |
| `type` | smallint | 0 person, 1 group |
| `principal` | varchar(64), index | uid or gid |

Unique on (`account_uid`, `type`, `principal`). At least one person must be named on create, change and convert. A named service account is refused.

**Active manager**: a person named directly or belonging to a named group, who exists, is enabled, is not a service account and is eligible under the policy. An account without any active manager is shown as such and reported once to instance and service-account admins.

## sa_pairing_codes

| Field | Type | Rules |
|---|---|---|
| `id` | PK | |
| `account_uid` | index | |
| `code_hash`, `salt` | varchar | HMAC with the instance secret |
| `created_by`, `created_at`, `expires_at` | | Expiry is creation plus 7 days |
| `max_devices` | smallint | 1–50, default 1 |
| `used` | smallint | ≤ `max_devices` |
| `failed` | smallint | ≤ 5 |
| `state` | smallint | active, used_up, locked, expired, replaced, ended |

```text
active ──used = max_devices──▶ used_up      active ──5 wrong tries──▶ locked
active ──7 days──▶ expired                  active ──new code──▶ replaced
active ──account disabled──▶ ended
```

At most one active code per account, ensured by replacing the old one and creating the new one in one transaction that first locks the account row. Successful pairings do not change `failed`.

## sa_delivery

| Field | Type | Rules |
|---|---|---|
| `account_uid` | PK | |
| `url`, `set_by`, `set_at` | nullable | Effective URL |
| `proposed_url`, `proposed_token_id`, `proposed_at` | nullable | One open proposal; a newer one replaces it |

URLs: absolute `http` or `https`, at most 2000 characters, no user info, no fragment. Confirming requires the exact proposed URL the manager saw, so a proposal replaced meanwhile cannot be confirmed by accident.

## sa_delivery_log

| Field | Type | Rules |
|---|---|---|
| `id` | PK | |
| `account_uid`, `created_at` | index | |
| `token_id` | nullable | Null for tests |
| `is_test` | bool | |
| `url` | varchar(2000) | As contacted |
| `status` | smallint nullable | Null when no reply |
| `error` | varchar(64) nullable | Fixed code, e.g. `timeout`, `redirect`, `destination_refused` |
| `duration_ms` | int | |
| `reply` | text | At most 4 KB, redacted, valid UTF-8 |

Removed after 90 days.

## sa_scan_visits and sa_scan_files

| Field | Type | Rules |
|---|---|---|
| `sa_scan_visits.id` | PK | |
| `visit_key` | varchar(64), unique | Random, returned to the device |
| `token_id`, `recipient_uid` | index | |
| `folder_id` | bigint | Folder delivered to |
| `started_at`, `last_scan_at`, `ended_at` | | |
| `sa_scan_files.id` | PK | |
| `visit_id` | index | |
| `file_id`, `etag`, `created_at` | | |

A visit is open while `ended_at` is null and `last_scan_at + 10 minutes > now`. An upload joins the open visit for the same token and recipient, or starts one. Reading does not extend it.

A file is served only if the visit is open, belongs to the calling token, the recipient is still eligible, and the file is in `folder_id` with the recorded ETag. Rows are removed one day after the visit ends.

## Policies and preferences

App config of `service_accounts`, declared in the config lexicon:

| Key | Type | Default | Rules |
|---|---|---|---|
| `accounts_enabled` | bool | true | Not `enabled`, which the server uses in every app's config to say that the app itself is enabled |
| `max_token_lifetime_days` | int | 90 | 7–365 |
| `manager_groups` | array | `[]` | Empty means everyone |
| `delivery_enabled` | bool | true | |
| `approved_destinations` | array | `[]` | Normalised `scheme://host:port` |

User preferences of `service_accounts`: `scan_folder_id` (int, absent or 0 means `/Scans`), `scan_opt_out` (bool, default false) and `reported_without_manager` (bool, set on the service account while admins know that it has no active manager).

Core keeps the app config flag `core/service_accounts_in_use`. Until the first service account exists it is unset, and no service-account table is queried.

## Lifecycle effects

| Event | Effect |
|---|---|
| Service account deleted | Tokens, codes, delivery settings, log, managers and visits removed. Activity entries stay until they expire, because apps cannot delete them through the public API; they are shown with the account name |
| Person deleted | Removed as manager; badge number and visits removed; accounts left without manager reported |
| Group deleted | Removed as manager and from `scan_groups`; same check |
| Person disabled, group membership or eligibility changed | "No active manager" check |
| Token invalidated by any path | Companion row and open visits removed |

The check also runs in the daily cleanup job, since external user directories change without events.
