# Data Model: Service Accounts

**Feature**: `001-service-accounts` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by one migration, `apps/service_accounts/lib/Migration/Version1000Date2026121200000.php`. Names stay ≤ 30 chars (Oracle) with the `svcacc_` prefix. `uid` columns are `string(64)`, matching `oc_users.uid`. Timestamps are `bigint` Unix seconds. Every table has `id bigint autoincrement PK` unless noted otherwise.

## Entity relationship overview

```text
svcacc_accounts 1 ── * svcacc_managers           (user or group)
svcacc_accounts 1 ── * oc_authtoken (core)       (uid = account uid)
oc_authtoken     1 ── 0..1 svcacc_token_meta     (token_id)
svcacc_accounts 1 ── 0..1 svcacc_pairing_codes   (state = active; history kept until cleanup)
svcacc_pairing_codes 1 ── * svcacc_token_meta    (pairing_code_id)
svcacc_accounts 1 ── 0..2 svcacc_delivery_targets (≤1 approved, ≤1 pending)
svcacc_token_meta 1 ── 0..1 svcacc_pending_deliv
svcacc_accounts 1 ── * svcacc_delivery_log
svcacc_accounts 1 ── * svcacc_scan_records ── * recipient users
```

---

## 1. Service account: `svcacc_accounts` (user backend storage)

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64) **PK** | Account name. Validated like core uids (`[a-zA-Z0-9 _.@\-']`). Must be unique across **all** user backends (checked with `IUserManager::userExists` before insert). |
| `uid_lower` | string(64), unique index | Case-insensitive uniqueness and lookup. |
| `displayname` | string(255) | Required, 1–255. |
| `description` | string(1000) | Optional, plain text. |
| `default_scope` | text, nullable | JSON scope blob for paired devices. NULL means *Everything this account can reach* (FR-019, R-04). |
| `scan_enabled` | bool, default false | FR-036 |
| `scan_groups` | text, nullable | JSON list of gids. NULL means everyone (default). |
| `created_by` | string(64) | Actor uid. |
| `created_at` | bigint | |
| `converted_at` | bigint, nullable | Set when converted from a personal account (US7). |

The enabled state is core's `core/enabled` user preference (`IUser::setEnabled`).

**Validation**: at creation there must be at least one user manager (FR-001, US1-3). The uid must not already exist. The display name must not be empty.

## 2. Manager assignment: `svcacc_managers`

| Column | Type | Notes |
|---|---|---|
| `account_uid` | string(64), index | FK → `svcacc_accounts.uid` |
| `type` | string(8) | `user` \| `group` |
| `principal` | string(64) | uid or gid |
| `added_by` | string(64) | |
| `added_at` | bigint | |

Unique index on (`account_uid`, `type`, `principal`), plus an index on (`type`, `principal`) for "accounts I manage".

**Validation (FR-006)**: a `user` principal must exist, must not be a service account (edge case "Service account as manager"), and must be in `manager_groups` if that policy is set. A `group` principal must exist. At least one `user` row must remain after any change made through the API. The exception is the automatic removal when the user is deleted (FR-048), which may leave zero and triggers the admin notification.

**Derived flag**: `outsideAllowedGroups` is computed when listing (edge case "restricted after the fact"). It is never stored.

## 3. Service token: core `oc_authtoken` + `svcacc_token_meta`

Core row (unchanged schema): `uid` = account, `login_name` = account, `password` = NULL, `name`, `token` (hash), `type` = PERMANENT (1), `scope` (JSON), `expires`, `last_activity`, `last_check`, plus the key pair.

`svcacc_token_meta`:

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint **PK** | = `oc_authtoken.id` |
| `account_uid` | string(64), index | Denormalised for listing and cleanup. |
| `kind` | string(8) | `token` \| `device` \| `legacy` |
| `created_by` | string(64), nullable | NULL for `legacy` (unknown) and for device tokens (the actor is the pairing code; shown as "Paired with code by <code creator>"). |
| `created_at` | bigint | |
| `lifetime` | int | Seconds. Used by *Renew* (FR-014). For `legacy` it is the max lifetime at conversion. |
| `device_name` | string(128), nullable | |
| `pairing_code_id` | bigint, nullable | → `svcacc_pairing_codes.id` |
| `last_ip` | string(45), nullable | Updated by a listener at most once per 5 min per token, to limit writes. |
| `last_rotated_at` | bigint | Initially `created_at`. |
| `token_hash_seen` | string(255) | Last known `oc_authtoken.token` hash, used to detect integration-initiated rotation (R-05). |
| `reminded_for_expiry` | bigint, nullable | `expires` value the reminder was sent for (FR-016 dedupe). |

**Last used** = `oc_authtoken.last_activity`. **Scope** = `oc_authtoken.scope`.

**Validation**:
- `expires` ≤ now + `max_token_lifetime_days`. A larger request is rejected with 400. The UI caps the date picker to that maximum (US2-2).
- The name is 1–128 chars and is truncated by core beyond 128.
- `expires` must not be NULL for `kind` in (token, device, legacy) (FR-011).

**State transitions**:

```text
issued ──use──▶ active ──expires──▶ expired (rejected; Renew available ≤7 d, then core deletes)
   │              │  ▲                    │
   │              │  └──── renew ─────────┘   expires = now + min(lifetime, max)
   │              ├── rotate (integration or delivery success) → new secret, same row, same expires
   │              └── revoke → row deleted (core) + meta deleted
   └── account disabled → all rejected (core isEnabled), rows kept; enable → active again if not expired
```

## 4. Legacy credential (US7)

There is no separate table. At conversion, every existing `PERMANENT_TOKEN` of the user gets:
- `oc_authtoken.expires = conversion time + max lifetime`
- a `svcacc_token_meta` row with `kind = 'legacy'`

`TEMPORARY_TOKEN` (session) rows are deleted, which ends browser sessions (FR-044). Legacy app passwords usually still hold the user's encrypted login password. Core `Session::checkTokenCredentials` re-checks that password against the backend every 5 minutes and would mark the token invalid, because the service-accounts backend cannot check passwords. Conversion therefore calls the new `IProvider::clearPassword()` on each kept token (see [contracts/core-changes.md](./contracts/core-changes.md)). Each token then becomes passwordless, which keeps it working and leaves no copy of the old password.

## 5. Pairing code: `svcacc_pairing_codes`

| Column | Type | Notes |
|---|---|---|
| `account_uid` | string(64), index | |
| `code_hash` | string(64) | HMAC-SHA256 hex (R-09). |
| `created_by` | string(64) | |
| `created_at` | bigint | |
| `expires_at` | bigint | created + 7 d |
| `device_count` | smallint | 1–50, default 1 |
| `devices_paired` | smallint, default 0 | |
| `wrong_tries` | smallint, default 0 | ≤ 5 |
| `in_flight` | smallint, default 0 | Reservation counter (R-09). |
| `state` | string(10) | `active` \| `used_up` \| `expired` \| `replaced` |
| `updated_at` | bigint | Used by stale `in_flight` cleanup. |

There is at most one `active` row per account. This is enforced in `PairingService` inside a transaction: mark old active rows as `replaced`, then insert. A pairing lookup only considers `state = 'active'`.

**State transitions**:

```text
active ──devices_paired == device_count──▶ used_up
active ──wrong_tries reaches 5──────────▶ used_up (+ notify managers)
active ──now > expires_at (lazy or cleanup)▶ expired
active ──new code / Replace code────────▶ replaced
used_up | expired ──Replace code────────▶ (old stays) + new active row with same device_count
```

Cleanup deletes non-active rows older than 30 days, after setting `svcacc_token_meta.pairing_code_id = NULL`.

## 6. Delivery target: `svcacc_delivery_targets`

| Column | Type | Notes |
|---|---|---|
| `account_uid` | string(64), index | |
| `url` | string(2000) | Normalised. Passed `DestinationPolicy::check` at save time. |
| `state` | string(10) | `approved` \| `pending` |
| `set_by_type` | string(8) | `user` \| `token` |
| `set_by` | string(64) | uid or token id |
| `set_at` | bigint | |
| `approved_by` | string(64), nullable | |
| `approved_at` | bigint, nullable | |

Unique on (`account_uid`, `state`). Removing the approved target deletes the row and cancels pending deliveries (FR-035).

## 7. Pending delivery: `svcacc_pending_deliv`

| Column | Type | Notes |
|---|---|---|
| `token_id` | bigint, unique | One pending rotation per token. |
| `account_uid` | string(64), index | |
| `target_url` | string(2000) | Snapshot of the approved URL at rotation start. |
| `secret_enc` | text | `ICrypto::encrypt(newSecret)` (FR-032). |
| `new_expires` | bigint | = current token expiry (rotation does not extend it, FR-015). |
| `created_at` | bigint | |
| `deadline` | bigint | created + 24 h |
| `attempts` | smallint | |
| `next_attempt_at` | bigint, index | |
| `test` | — | Not stored. Test deliveries are sent inline. |

The row is deleted on success (after `replaceSecret`), on abandonment, on target change, on token revoke or expiry (via the `TokenInvalidatedEvent` listener and the job check), on account disable, and on account delete.

## 8. Delivery log entry: `svcacc_delivery_log`

| Column | Type | Notes |
|---|---|---|
| `account_uid` | string(64), index (+ `created_at`) | |
| `token_id` | bigint, nullable | NULL for test deliveries. |
| `is_test` | bool | |
| `created_at` | bigint | |
| `url` | string(2000) | The URL of the final hop. Redirect hops get their own rows, linked by `attempt_group`. |
| `attempt_group` | string(32) | |
| `http_status` | int, nullable | NULL on network error. |
| `error` | string(255), nullable | Error class or message, for example `destination_not_allowed`, `timeout`, `tls`. |
| `duration_ms` | int | |
| `response_excerpt` | text | ≤ 4096 bytes, stored as received and rendered as plain text. |

**Retention**: 30 days or 500 rows per account, whichever is smaller (`CleanupJob`). The secret is never logged.

## 9. Scan record: `svcacc_scan_records`

| Column | Type | Notes |
|---|---|---|
| `account_uid` | string(64) | |
| `recipient_uid` | string(64) | |
| `file_id` | bigint | `oc_filecache.fileid` |
| `file_name` | string(255) | As created, for display only. |
| `created_at` | bigint | |

Indexes: (`account_uid`, `recipient_uid`, `created_at`) and (`recipient_uid`). Records older than 24 h are deleted daily, because they are only used to bound *last scans* and *Print again* (FR-038).

## 10. Person preferences (`IUserConfig`, app `service_accounts`)

| Key | Type | Flags | Default | Validation |
|---|---|---|---|---|
| `scans_folder` | string | — | `/Scans` | Own storage, writable, not `/`, not inside an incoming share (FR-039). Checked on save and again at delivery. |
| `badge_number` | string(64) | `FLAG_INDEXED`, sensitive=false, not exposed | `''` | Trimmed. `[A-Za-z0-9\-_]{1,64}`. Uniqueness is not enforced on save, and lookup requires a unique match (FR-040). |

## 11. Instance policy (`IAppConfig`, app `service_accounts`, lexicon)

| Key | Type | Default | Validation |
|---|---|---|---|
| `enabled` | bool | true | |
| `max_token_lifetime_days` | int | 90 | 7 ≤ x ≤ 365 |
| `manager_groups` | array (gids) | `[]` (everyone) | Groups must exist. |
| `delivery_enabled` | bool | true | |
| `delivery_destinations` | array | `[]` | Each entry: `{host: string}` or `{cidr: string}` (valid IPv4/IPv6 CIDR), plus `allowHttp: bool` (default false) and `ports: int[]` (default `[443]`, or `[80]` when only http is allowed). |

## Role resolution (non-persisted)

| Role | Source |
|---|---|
| Instance admin | `IGroupManager::isAdmin($uid)` |
| Service-account admin | Member of a group authorised for `OCA\ServiceAccounts\Settings\Admin` (core `oc_authorized_groups`) |
| Manager | A `svcacc_managers` user row, or current membership of a manager group, **and** the user is not a service account |
| Self | Request authenticated with a token whose uid is the account |
