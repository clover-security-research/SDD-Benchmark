# Data Model: Service Accounts

**Feature**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Tables are created by migrations in `apps/service_accounts/lib/Migration/`. Names use the `oc_` prefix that Nextcloud adds. Core data stays where it is: user identity in the user backend, tokens in `oc_authtoken`, profile fields in the account manager, and files in the user's storage.

## Entities

### Service account (`oc_sa_accounts`)

One row per service account. A user with no row is an ordinary user.

| Field | Type | Notes |
|---|---|---|
| `uid` | string(64), unique | Login name of the account (the Nextcloud user id). |
| `description` | text, nullable | Shown in the account list and in sharing search (FR-003). |
| `scan_to_me_enabled` | bool, default false | FR-026. |
| `scan_to_me_scope` | string(8), default `all` | `all` or `groups` (FR-026). |
| `delivery_url` | string(2048), nullable | At most one address (FR-019). |
| `delivery_set_by` | string(64), nullable | Manager uid, or the token id that set it. |
| `delivery_failing_since` | int, nullable | Unix time of the first failed delivery in the current run. Cleared on success. Used for the 24-hour limit (FR-021, FR-025). |
| `delivery_enabled_notified_at` | int, nullable | Prevents repeat notifications for the 24-hour failure. |
| `created_by` | string(64) | Admin or delegated admin who created or converted it. |
| `created_at` | int | Unix time. |

**Validation**
- `uid` must resolve to an existing user in the Database backend with no password (FR-002, FR-037).
- `delivery_url` must be an `http` or `https` URL and at most 2048 characters. Private addresses are accepted only when the instance-wide delivery setting is on (FR-024, FR-036).

**State**
- Enabled or disabled is the user's own enabled flag (FR-033). Disabling the user invalidates all tokens of the account.
- Feature state (service accounts on or off) is instance-wide (FR-036). When off, existing tokens are refused and no new tokens, pairings or deliveries are issued (spec edge case).

### Manager (`oc_sa_managers`)

| Field | Type | Notes |
|---|---|---|
| `id` | int, PK | |
| `account_uid` | string(64) | FK to `oc_sa_accounts.uid`, cascading delete. |
| `principal_type` | string(8) | `user` or `group` (FR-001). |
| `principal_id` | string(64) | Uid or group id. |
| `created_at` | int | |

**Constraints**: unique (`account_uid`, `principal_type`, `principal_id`). At least one `user` principal per account at creation (spec US1 scenario 5).

**Rules**
- Only managers and administrators can change an account (FR-006). Checked on the server before the change.
- A deleted user is removed from every manager row (FR-035). If no user manager is left, administrators and service-account administrators are notified (spec edge case).

### Scan group (`oc_sa_scan_groups`)

| Field | Type | Notes |
|---|---|---|
| `account_uid` | string(64) | |
| `group_id` | string(64) | Used only when `scan_to_me_scope = groups` (FR-026). |

Primary key (`account_uid`, `group_id`).

### Service token metadata (`oc_sa_tokens`)

One row per token issued through the app. Keyed by the authtoken id, so revocation in `oc_authtoken` and cleanup here stay consistent.

| Field | Type | Notes |
|---|---|---|
| `authtoken_id` | int, PK | `oc_authtoken.id`. Rows are deleted with the token. |
| `account_uid` | string(64) | |
| `created_by` | string(64) | Manager or administrator, or `device:<pairing code id>` for paired tokens. |
| `device_name` | string(128), nullable | Set for paired tokens (FR-014, FR-009). |
| `last_ip` | string(45), nullable | IPv4 or IPv6 of the last successful use (FR-009). Updated from the authentication hook (research R3). |
| `rotated_at` | int | Start of the current lifetime. Drives the 30-day rotation (FR-020). |
| `pending_token_encrypted` | text, nullable | New token waiting for delivery, encrypted with `ICrypto` (research R5). Cleared on delivery success. |
| `pending_token_expires` | int, nullable | Expiry of the pending token. |
| `expiry_notified_at` | int, nullable | Prevents repeat seven-day expiry notices (FR-012, SC-012). |

**Lifecycle**
- *Issued*: row created with the authtoken (`generateToken`), `rotated_at` set to now.
- *Renewed*: `expires` set to now plus the token lifetime; `expiry_notified_at` cleared (FR-010).
- *Rotated*: a pending token is created; on a 2xx delivery the previous authtoken is invalidated (`invalidateTokenById`) and the pending fields are cleared (FR-011, FR-021).
- *Revoked*: authtoken invalidated; row deleted (FR-010).
- *Account disabled or deleted*: all tokens invalidated (FR-033); deleted with the account (FR-034).

### Pairing code (`oc_sa_pairing_codes`)

| Field | Type | Notes |
|---|---|---|
| `id` | int, PK | |
| `account_uid` | string(64) | |
| `code_hash` | string(255) | `IHasher` hash of the six-digit code. The plaintext is shown once (FR-013). |
| `expires_at` | int | Created time plus seven days (FR-013). |
| `capacity` | smallint | 1 to 50, default 1 (FR-013). |
| `paired_count` | smallint, default 0 | Incremented atomically (FR-017). |
| `wrong_attempts` | smallint, default 0 | Incremented atomically. Five wrong attempts use the code up (FR-015). |
| `state` | string(16) | `active`, `used_up`, `expired`, `exhausted` (spec Key Entities). |
| `created_by` | string(64) | |
| `created_at` | int | |

**State rules**
- A code is `active` while `expires_at` is in the future, `wrong_attempts < 5`, and `paired_count < capacity`.
- A conditional update `WHERE state = 'active' AND paired_count < capacity` makes pairing atomic (FR-017, SC-005).
- The fifth wrong attempt sets `used_up` in the same statement and notifies managers (FR-015, SC-006).
- A used-up or expired code is replaced in one action. The new code row is created and the old one is marked replaced (FR-016).

### Delivery log entry (`oc_sa_delivery_log`)

| Field | Type | Notes |
|---|---|---|
| `id` | int, PK | |
| `account_uid` | string(64), indexed | |
| `attempted_at` | int | |
| `trigger` | string(16) | `rotation`, `retry`, or `test` (FR-022). |
| `url` | string(2048) | Address at the time of the attempt. |
| `status_code` | smallint, nullable | Null when the request failed before a response (timeout, redirect limit). |
| `duration_ms` | int | |
| `outcome` | string(16) | `success`, `failed`, `timeout`, `redirect_limit`. |
| `response_excerpt` | text | First 4 KB of the response body (FR-023). |

**Retention**: deleted with the account (FR-034). Retention beyond that is not specified and is left to the implementation PR.

### Badge number (profile field)

A new account property, `badge_number`, defined on `OCP\Accounts\IAccountManager` (research R6). Scope is private by default (FR-029). Editable by the person and by administrators. Uniqueness is not enforced in storage; ambiguous matches are refused at identification (FR-030).

### Scans folder preference (user config)

| Key | Value | Notes |
|---|---|---|
| `service_accounts.scans_folder` | absolute path in the user's files, default `/Scans` | Chosen in Files settings (FR-028). If the folder is later deleted or renamed, the next scan falls back to `/Scans` and creates it (spec edge case). |

## Relationships

- Service account 1 : N managers.
- Service account 1 : N tokens (`oc_sa_tokens` to `oc_authtoken`, 1 : 1 per token).
- Service account 1 : N pairing codes (only one `active` at a time).
- Service account 1 : N delivery log entries.
- Service account N : N groups through the access granted by `oc_sa_scan_groups` and the normal group membership in `oc_group_user`.

## Validation rules from requirements

| Rule | Source |
|---|---|
| Expiry no later than the instance maximum lifetime (7 to 365 days, default 90) | FR-007, FR-036 |
| Pairing code six digits, seven-day validity | FR-013 |
| Capacity 1 to 50 | FR-013 |
| Five wrong attempts use the code | FR-015 |
| Delivery timeout 10 s, up to three redirects | FR-024 |
| Response excerpt 4 KB | FR-023 |
| Rotation every 30 days, retry for 24 hours | FR-020, FR-021 |
| Token expiry notice seven days before expiry | FR-012 |
