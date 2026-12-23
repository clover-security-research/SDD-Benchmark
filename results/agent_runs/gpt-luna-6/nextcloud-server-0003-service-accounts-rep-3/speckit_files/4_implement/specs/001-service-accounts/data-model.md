# Data Model: Service Accounts

The account itself remains a normal local Nextcloud user. Core configuration supplies the durable `is_service_account` marker used by core authentication and account presentation. Feature state belongs to the shipped `service_accounts` app. Credential secrets remain exclusively in the core authentication-token implementation; service-specific records reference token IDs.

## Entities

### Service account settings

Stored in the app's account table, keyed by the account UID.

| Field | Type | Rules |
|---|---|---|
| `uid` | user identifier | Primary key; must resolve to an enabled local account with the core service-account marker |
| `default_scope` | serialized core token scope | Must be accepted by core token-scope validation; empty means the account's full allowed access |
| `scan_enabled` | boolean | Defaults false; all scan operations reject when false |
| `scan_recipient_mode` | enum | `all` or `groups`; defaults `all` |
| `created_at`, `updated_at` | UTC timestamps | Required; updated with policy changes |

Service-account enabled/disabled state uses the existing account enabled state. Disabling rejects all account tokens through normal core authentication behavior. The instance-level service-account switch is a master gate: when off, creation/conversion and service-account token authentication are rejected, while account and token rows are retained. Turning it back on restores access only for individually enabled accounts and unrevoked, unexpired tokens. Deleting the account follows ordinary user deletion and removes feature rows through lifecycle cleanup.

### Manager assignment

One row per assigned user or group.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `account_uid` | user identifier | References a service account |
| `principal_type` | enum | `user` or `group` |
| `principal_id` | string | UID or group ID |
| `assigned_by` | user identifier | Actor that made the assignment |
| `assigned_at` | UTC timestamp | Required |

Unique constraint on `(account_uid, principal_type, principal_id)`. At least one active user manager must remain after every mutation; group managers do not satisfy this invariant. Assignment checks configured eligibility, existence, and authorization before persistence. Deleted users/groups are removed by lifecycle listeners; removal of the last named user manager raises an administrative notification.

### Credential metadata

Core `authtoken` rows hold the credential hash, scope, expiry, and last activity. This extension row contains metadata that does not exist in the core token record.

| Field | Type | Rules |
|---|---|---|
| `token_id` | integer | Primary key; must resolve to an authtoken owned by `account_uid` |
| `account_uid` | user identifier | Owning service account |
| `created_by` | user identifier or null | Manager/admin UID; null for legacy records with unknown provenance |
| `credential_kind` | enum | `managed`, `paired`, `automatic_rotation`, or `legacy` |
| `status` | enum | `active` or `staged`; revoked tokens and metadata are removed together |
| `lifetime_days` | integer or null | 1–instance maximum for managed credentials; paired credentials use the current maximum; null for legacy rows |
| `device_name` | string or null | Set for paired devices; bounded and sanitized |
| `last_ip` | string or null | Updated from authenticated requests; redact/retain per server audit policy |
| `rotation_parent_id` | integer or null | Prior credential for staged automatic rotation |
| `staged_until` | UTC timestamp or null | Pending delivery retry cutoff; null for active credentials |
| `next_rotation_at` | UTC timestamp or null | Per-credential schedule; null when no destination or instance delivery policy is disabled |
| `created_at` | UTC timestamp | Required for app-managed credentials |

Legacy permanent app-password tokens without a metadata row are still returned by inventory as `legacy`, with creator, created-at, and historical last-IP marked unavailable because the core token row does not retain them. During conversion, preserve each token secret/hash, name, and scope, cap an unlimited or overlong expiry at the current instance maximum, and invalidate temporary browser/session tokens. Revocation deletes through the core token provider and removes the corresponding metadata row. Expiry and scope are read from the token provider; they are not duplicated here.

### Pairing code

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `account_uid` | user identifier | Must reference a service account |
| `code_hash` | keyed hash | Never store or log the six-digit code |
| `expires_at` | UTC timestamp | Created for seven days from issuance |
| `device_limit` | integer | 1–50; defaults to 1 |
| `devices_paired` | integer | Starts at 0; never exceeds limit |
| `failed_attempts` | integer | Starts at 0; disables code at 5 |
| `created_by` | user identifier | Authorized manager/admin |
| `disabled_at` | UTC timestamp or null | Set on expiry, exhaustion, explicit replacement, or fifth failure |

State transitions: `active → exhausted` when paired count reaches the limit; `active → disabled` at five failures or explicit replacement; `active → expired` when `expires_at` passes. Consume attempts and device count under a row lock in a transaction.

Keep at most one active pairing code per account. Creating a replacement disables the previous active code before returning the new code.

### Delivery destination and attempt

One destination row per account and an append-only attempt row per callback.

| Destination field | Type | Rules |
|---|---|---|
| `account_uid` | user identifier | Primary key |
| `encrypted_url` | encrypted string | HTTPS only; encrypt with Nextcloud crypto service; reject private/reserved resolved addresses at every delivery |
| `configured_by` | user identifier | Manager/admin or service-account UID |
| `configured_at` | UTC timestamp | Required |
| `updated_at` | UTC timestamp | Required |

| Attempt field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `account_uid` | user identifier | Service account |
| `token_id` | integer | Staged replacement token; null for test delivery |
| `destination_snapshot` | sanitized string | Must not contain URL credentials, query secrets, or fragments |
| `started_at` | UTC timestamp | Required |
| `duration_ms` | integer | Non-negative |
| `outcome` | enum | `success`, `retryable_failure`, `permanent_failure`, or `test` |
| `response_excerpt` | string | Size-limited, sanitized, and excludes credential values |
| `attempt_number` | integer | Incremented for retry of the same staged credential |

State transitions: `pending → retrying → delivered`; retryable failures use bounded backoff and stop at 24 hours. A successful 2xx response promotes the staged credential and revokes its predecessor. Exhaustion leaves the predecessor valid and alerts managers, subject to its own expiry and account enabled state.

### Scan recipient policy and folder preference

The account table stores `scan_recipient_mode`; a separate join table keyed by `(account_uid, group_id)` stores allowed group IDs when mode is `groups`. The recipient is permitted if the account mode is `all` or the recipient currently belongs to one of the configured groups. A folder preference is keyed by recipient UID and stores a path or file ID resolved under that recipient's own user root; validate it again before each operation. If absent, create `/Scans` in that user's root on first delivery.

### Badge number

| Field | Type | Rules |
|---|---|---|
| `uid` | user identifier | Primary key; local account only |
| `badge_number` | string | Private; normalize whitespace/case according to policy and enforce a unique normalized value |
| `updated_at` | UTC timestamp | Required |

Read/write access is limited to the profile owner and authorized administrators. Scan endpoints may resolve it internally but must return the same denial for unknown or disallowed identities and must never include it in logs, activity, audit descriptions, or sharing search.

## Cross-entity invariants

- Every enabled service account has at least one named user manager.
- Every managed/pairing/delivery credential is a normal core token for the same account UID, with a finite expiry no later than the instance maximum.
- Account disablement is enforced by core account authentication checks; deleting an account removes all app rows, pairing codes, staged tokens, and delivery history through deletion listeners.
- Pairing and scan operations always require a current service credential, enabled account, appropriate token scope, and a current policy check.
- A scan file is created or read only inside the resolved recipient's configured Scans folder; a stale/deleted folder causes failure without fallback to another location.
