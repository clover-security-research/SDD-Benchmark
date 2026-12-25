# Data Model: Service Accounts

**Feature**: `001-service-accounts` | **Date**: 2026-12-24 | **Inputs**: [spec.md](./spec.md), [research.md](./research.md)

Tables use the `oc_` prefix and the app's table naming. Column types follow `OCP\DB\Types` as used in `apps/files_reminders/lib/Migration/`. Identifiers `uid` are Nextcloud user ids. Timestamps are `DATETIME` in UTC unless noted.

## Entities

### 1. Service account (`service_accounts`)

One row per service account. The row exists only for accounts that are service accounts; a core user without a row is an ordinary user.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `uid` | string(64) | no | PK. Core user id. |
| `display_name` | string(255) | no | Copied to the core account at creation, kept for listing. |
| `description` | string(1024) | yes | |
| `enabled` | boolean | no | Default true. Disable and re-enable (FR-036). Core user stays enabled (R3). |
| `scan_enabled` | boolean | no | Scan to me on or off (FR-028). Default false. |
| `scan_audience` | string(16) | no | `all` (default) or `groups` (FR-028). |
| `delivery_url` | string(2048) | yes | At most one (FR-021). |
| `delivery_set_by` | string(64) | yes | Uid that set the URL, for the log. |
| `last_rotation_at` | datetime | yes | Set on each rotation (FR-022). |
| `created_at` | datetime | no | |
| `created_by` | string(64) | no | Uid of the administrator or service-account administrator. |
| `converted_from_ordinary` | boolean | no | True for accounts converted in place (FR-038). |

**Indexes**: PK(`uid`); index on `enabled`.

**Validation rules**
- `uid` must refer to an existing core user at creation (FR-001). On conversion it must be an ordinary local user (FR-038).
- `display_name` and `uid` are required. `description` is optional.
- `delivery_url` must be an `http` or `https` URL with a host, at most 2048 characters (FR-021, FR-026).
- `scan_audience = groups` requires at least one row in `service_account_scan_groups` (FR-028).

**State transitions**

```text
created (enabled) ──disable (manager/admin)──▶ disabled
disabled ──enable (administrator only)──▶ enabled
enabled|disabled ──delete (instance administrator only)──▶ removed (cascade, FR-037)
ordinary user ──convert (administrator, names manager)──▶ enabled (converted_from_ordinary = true)
```

### 2. Manager (`service_account_managers`)

Who may look after a service account. A manager is a user or a group (FR-001, Key Entities).

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | bigint, autoincrement | no | PK |
| `account_uid` | string(64) | no | FK to `service_accounts.uid` (cascade delete) |
| `principal_type` | string(8) | no | `user` or `group` |
| `principal_id` | string(64) | no | Uid or group id |
| `added_by` | string(64) | no | |
| `added_at` | datetime | no | |

**Indexes**: unique(`account_uid`, `principal_type`, `principal_id`); index on (`principal_type`, `principal_id`) for the user-deletion listener (FR-040).

**Rules**
- At least one manager must remain. A manager removal that would leave none is refused, except when the account is being deleted (FR-040 wording covers removal by account deletion; the rule for the last manager is enforced on manual removal).
- Managers are ordinary users. Adding a manager never changes any admin rights (FR-005).
- A user-deletion event removes the user's rows in this table. If an account is left with no manager, administrators and service-account administrators are notified (FR-040).

### 3. Pairing code (`service_account_pairing_codes`)

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | bigint, autoincrement | no | PK |
| `account_uid` | string(64) | no | |
| `code_hash` | string(255) | no | Hash of the 6-digit code (R5). The code is never stored in clear text. |
| `devices_allowed` | smallint | no | 1 to 50, default 1 (FR-015) |
| `devices_paired` | smallint | no | Default 0. Incremented atomically (R5). |
| `wrong_attempts` | smallint | no | Default 0. Limit 5 (FR-017). |
| `state` | string(16) | no | `active`, `used_up` (wrong attempts reached 5), `replaced` (manager replaced it, FR-020), `completed` (all devices paired), `expired` is derived from `expires_at` |
| `expires_at` | datetime | no | created_at + 7 days (FR-015) |
| `created_at` | datetime | no | |
| `created_by` | string(64) | no | |

**Indexes**: index on (`account_uid`, `state`); index on `expires_at` (cleanup).

**Rules and state transitions**

```text
active ──devices_paired reaches devices_allowed──▶ completed
active ──wrong_attempts reaches 5──▶ used_up   (managers notified, FR-017)
active ──manager replaces code──▶ replaced     (FR-020)
active ──now > expires_at──▶ expired (derived)
```

- A code is accepted only while `state = active`, `now <= expires_at`, the account is enabled, and the account exists (edge case: pairing after account deletion refused).
- Only one `active` code per account at a time: creating a new code sets the previous `active` code to `replaced` (User Story 3, AS5).
- Every refusal returns the same generic message (FR-018).

### 4. Device (`service_account_devices`)

A device paired with a code. It links the device name to the token it received.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | bigint, autoincrement | no | PK |
| `account_uid` | string(64) | no | |
| `token_id` | bigint | no | Core `oc_authtoken` id. Unique. |
| `device_name` | string(255) | no | Also used as the token name (FR-016) |
| `pairing_code_id` | bigint | no | FK to `service_account_pairing_codes.id` |
| `paired_at` | datetime | no | |

**Indexes**: unique(`token_id`); index on (`account_uid`).

### 5. Service token metadata (`service_account_tokens`)

The core token row (`oc_authtoken`) holds the credential, name, expiry, last used and last IP. This table holds the service-account-specific fields the core does not have.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `token_id` | bigint | no | PK. Core `oc_authtoken` id. |
| `account_uid` | string(64) | no | |
| `created_by` | string(64) | no | Uid of the manager who issued it, or `rotation`/`pairing` |
| `kind` | string(16) | no | `manual`, `paired`, `rotated`, `legacy` (converted app password) |
| `lifetime_days` | smallint | no | Applied on issue, renewal and rotation (FR-013) |
| `expiry_notified_at` | datetime | yes | Set when the 7-day notice is sent (FR-011) |

**Indexes**: index on (`account_uid`); index on `expiry_notified_at`.

**Rules**
- Expiry is stored on the core token (`setExpires`). The core rejects a token at expiry (R6).
- Renew sets expiry to `now + lifetime_days` (FR-010). Revoke removes the core token and this row.
- `legacy` rows are not created: legacy app passwords are identified from the core token list where `expires` is null (R12).

### 6. Delivery address and delivery log (`service_account_delivery_log`)

The URL itself is `service_accounts.delivery_url`. The log records every attempt.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | bigint, autoincrement | no | PK |
| `account_uid` | string(64) | no | |
| `attempted_at` | datetime | no | |
| `url` | string(2048) | no | Address at the time of the attempt |
| `trigger` | string(16) | no | `rotation`, `retry`, `test` (FR-024) |
| `http_status` | smallint | yes | Null if no response (timeout, connection error) |
| `duration_ms` | integer | no | |
| `response_excerpt` | text | yes | First 4 KB of the body (FR-025) |
| `outcome` | string(16) | no | `success`, `failed`, `timeout`, `gave_up` (24 h window closed) |

**Indexes**: index on (`account_uid`, `attempted_at`). Rows older than 90 days are removed by a daily job (retention is a decision recorded in the plan).

### 7. Pending rotation (`service_account_pending_tokens`)

A new token generated by rotation, held until delivery succeeds (R8, FR-023).

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | bigint, autoincrement | no | PK |
| `account_uid` | string(64) | no | At most one pending rotation per account (unique index). |
| `token_id` | bigint | no | Core id of the new token |
| `encrypted_value` | text | no | Token value encrypted with `OCP\Security\ICrypto` |
| `previous_token_id` | bigint | yes | The token that stays valid until delivery succeeds |
| `window_started_at` | datetime | no | Start of the 24-hour delivery window (FR-023) |
| `next_attempt_at` | datetime | no | Next retry time |
| `attempts` | smallint | no | |

**Indexes**: unique(`account_uid`) (at most one pending rotation per account); index on `next_attempt_at`.

**Rules and transitions**

```text
none ──rotation due──▶ pending (new token created, encrypted value stored)
pending ──delivery 2xx──▶ none (previous token invalidated, FR-023)
pending ──24 h elapsed without 2xx──▶ none (new token discarded, previous token kept until its expiry; managers notified, FR-027)
pending ──account disabled──▶ none (pending rotation discarded, edge case)
```

### 8. Scan to me settings and groups (`service_account_scan_groups`)

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `account_uid` | string(64) | no | |
| `group_id` | string(64) | no | Used when `scan_audience = groups` (FR-028) |

**Indexes**: PK(`account_uid`, `group_id`).

### 9. Badge number (`service_account_badges`)

A badge number identifies one person (FR-030). The app owns the uniqueness constraint; the value is also visible in the person's profile through the account manager.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `uid` | string(64) | no | PK. The person. |
| `badge` | string(64) | no | Unique. |
| `updated_at` | datetime | no | |

**Indexes**: PK(`uid`); unique(`badge`).

**Rules**: Private by default; editable by the person and by administrators (Key Entities). Duplicate save is refused (FR-030).

### 10. Scan record (`service_account_scans`)

Records each delivered scan so that the "recent scans" list and reprint see only scans delivered by this service account to this person (FR-033).

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | bigint, autoincrement | no | PK |
| `account_uid` | string(64) | no | Service account that delivered it |
| `person_uid` | string(64) | no | Person whose Scans folder received it |
| `file_id` | bigint | no | Core file id |
| `file_name` | string(255) | no | Name after collision suffixing (FR-032) |
| `delivered_at` | datetime | no | |

**Indexes**: index on (`account_uid`, `person_uid`, `delivered_at`) for the 5-item list.

### 11. Scans folder choice (user config, not a table)

Stored in the person's user config, app `service_accounts`, key `scans_folder`, default `/Scans` (FR-031). Read on each delivery; a missing folder falls back to `/Scans` and a notice is shown in the person's activity (edge case).

## Relationships

```text
service_accounts 1 ── * service_account_managers
service_accounts 1 ── * service_account_pairing_codes 1 ── * service_account_devices
service_accounts 1 ── * service_account_tokens   (token_id = oc_authtoken.id)
service_account_devices 1 ── 1 service_account_tokens   (same token_id)
service_accounts 1 ── * service_account_delivery_log
service_accounts 0..1 ── 0..1 service_account_pending_tokens
service_accounts 1 ── * service_account_scan_groups
service_accounts 1 ── * service_account_scans
oc_users (core) 0..1 ── 1 service_accounts   (uid)
oc_users (core) 0..1 ── 0..1 service_account_badges
```

Deleting a service account (FR-037) removes its rows in `service_account_managers`, `service_account_pairing_codes`, `service_account_devices`, `service_account_tokens`, `service_account_delivery_log`, `service_account_pending_tokens`, `service_account_scan_groups` and `service_account_scans`, and invalidates its core tokens. Its files follow the normal account deletion rules (FR-037).

## Mapping to spec requirements

| Requirement | Where it is held |
|-------------|------------------|
| FR-001, FR-005 | `service_accounts`, `service_account_managers` |
| FR-002 | `service_accounts` (type marker) + unusable password hash in core user |
| FR-007 to FR-014 | core token (`oc_authtoken`), `service_account_tokens` |
| FR-015 to FR-020 | `service_account_pairing_codes`, `service_account_devices` |
| FR-021 to FR-027 | `service_accounts.delivery_url`, `service_account_pending_tokens`, `service_account_delivery_log` |
| FR-028 to FR-035 | `service_accounts` (scan fields), `service_account_scan_groups`, `service_account_badges`, `service_account_scans`, user config `scans_folder` |
| FR-036, FR-037 | `service_accounts.enabled`, cascade delete |
| FR-038, FR-039 | `service_accounts.converted_from_ordinary`, core tokens with null expiry |
| FR-040 | `service_account_managers` + user-deletion listener |
