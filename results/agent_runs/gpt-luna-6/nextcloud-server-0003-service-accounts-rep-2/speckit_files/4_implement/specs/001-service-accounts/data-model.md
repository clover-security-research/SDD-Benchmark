# Data Model: Service Accounts

The feature keeps each service account as a normal Nextcloud user. The service-account marker and enabled state live in a core-owned registry so authentication can enforce them without loading the feature app. Other app-owned rows are keyed by stable user IDs; they do not replace user, group, share, token, or file records. Table names below are logical names and use the database table prefix at runtime.

## Core ServiceAccountRegistry (`service_accounts`)

One row per UID marked as a service account. This registry is maintained through `OCP\User\IServiceAccountManager` and core schema migrations.

| Field | Type | Rules |
|---|---|---|
| `user_id` | string, primary/unique key | Existing, non-empty Nextcloud UID; supports identities from local and external user backends |
| `enabled` | boolean | Account-level authentication switch; false rejects every credential and pairing operation |
| `created_at` | timestamp | Set by core at conversion/creation |

The same core service owns the instance-wide enabled flag (default true) in typed system configuration. Core checks the registry and global flag before accepting service-account credentials. Password and interactive authentication remain denied even when the service-account feature is globally disabled.

## Core token validation flag (`authtoken`)

Add a boolean password-independent-service-credential flag to the core token record. Core sets it only for new service credentials and for existing app-password tokens belonging to an account at conversion. This flag skips the user-password binding check only; normal token lookup, validity, scope, expiry, last-use tracking, per-account disablement, and instance-wide disablement remain mandatory. A core migration defaults the flag to false for every existing token.

## App Entities

### ServiceAccount (`svc_accounts`)

One row per service account with human-readable and lifecycle metadata. The existence of this row must agree with the core registry.

| Field | Type | Rules |
|---|---|---|
| `user_id` | string, primary/unique key | Existing, non-empty Nextcloud user UID; do not cascade-delete user backend data |
| `display_name` | string | Required; trimmed; presentation name, separate from login UID |
| `description` | text | Optional purpose description |
| `created_at` | timestamp | Set by server |
| `created_by` | string | Nextcloud UID of creating administrator/service-account administrator |
| `last_review_at` | nullable timestamp | Updated only by an explicit manager review, never by token rotation |
| `review_due_at` | nullable timestamp | Derived/set from review and configured maximum token lifetime |

The associated Nextcloud user remains the source of truth for group memberships, files, shares, and user backend. Create/convert operations register the core account type before exposing the account and add this row with manager assignments. Deletion removes both app metadata and the core registry entry after credentials are invalidated.

### ServiceAccountManager (`svc_account_managers`)

| Field | Type | Rules |
|---|---|---|
| `id` | integer primary key | Database generated |
| `service_user_id` | string | References `ServiceAccount.user_id` logically |
| `manager_type` | enum (`user`, `group`) | User or group manager assignment |
| `manager_id` | string | User UID or group GID |
| `assigned_at` | timestamp | Server generated |
| `assigned_by` | string | Actor UID |

Unique constraint: (`service_user_id`, `manager_type`, `manager_id`). Every active account must retain at least one assignment with `manager_type=user`; validate the invariant in the service layer inside the same transaction as manager removal/deletion handling. Group managers do not satisfy this requirement. Manager eligibility is checked on assignment using the current instance policy.

### ServiceTokenMetadata (`svc_token_meta`)

Additional management data for a row in core `authtoken` storage.

| Field | Type | Rules |
|---|---|---|
| `token_id` | integer, primary/unique key | Core token ID; core token remains authoritative for auth validity |
| `service_user_id` | string | Owning service account UID |
| `created_by` | nullable string | Manager/administrator UID; null for imported legacy records when the creator is unknown |
| `created_at` | timestamp | Issuance time |
| `expires_at` | timestamp | Must be within current configured maximum at issue/renew time |
| `last_ip` | nullable string | Updated from authenticated request activity; return only to authorized managers/account token |
| `device_name` | nullable string | Paired device display name; bounded and sanitized |
| `legacy` | boolean | True for retained app-password records discovered during account conversion |
| `rotation_due_at` | nullable timestamp | Set to issuance time plus 30 days when a delivery destination is configured; subsequent rotations reset it to the new credential's creation time plus 30 days |
| `pending_rotation_id` | nullable integer | Link to the in-flight replacement/delivery state |

The credential secret is returned only at issuance/rotation. Existing core token scope, authentication, activity, expiry, and revocation mechanisms remain in use. In-flight delivery secret material is encrypted at rest in the delivery entity and erased after delivery completion or cancellation.

### PairingCode (`svc_pairing_codes`)

| Field | Type | Rules |
|---|---|---|
| `id` | integer primary key | Database generated |
| `service_user_id` | string | Owning service account UID |
| `code_hash` | string | Hash of six-digit code; never store plaintext code |
| `created_by` | string | Manager/admin UID |
| `created_at` | timestamp | Server generated |
| `expires_at` | timestamp | Exactly seven days after creation |
| `device_limit` | integer | 1–50 inclusive; defaults to 1 |
| `paired_count` | integer | 0 through `device_limit` |
| `failed_attempts` | integer | 0–5; code is unusable at 5 |
| `exhausted_at` | nullable timestamp | Set on attempt limit or capacity exhaustion |

Pair validation and counter/token creation must be atomic. Expired, exhausted, disabled-account, or globally-disabled records cannot issue credentials. Replacing a code creates a new row and does not reset the old row's state.

### DeliveryDestination (`svc_delivery_dest`)

At most one row per service account.

| Field | Type | Rules |
|---|---|---|
| `service_user_id` | string, primary/unique key | Owning account |
| `uri` | string | HTTPS endpoint resolving only to publicly routable addresses; validated at configuration time and again for each request; redirects disabled |
| `configured_by` | string | Manager/admin or service-account UID for token-authenticated self-service |
| `configured_at` | timestamp | Server generated |
| `enabled` | boolean | Must also be permitted by instance-wide delivery policy |

Do not log authorization headers or credential bodies. Apply the server's outbound URL/network policy, bounded connect/request timeouts, and redirect restrictions before sending credentials.

### DeliveryAttempt (`svc_delivery_attempts`)

| Field | Type | Rules |
|---|---|---|
| `id` | integer primary key | Database generated |
| `service_user_id` | string | Owning account |
| `token_id` | nullable integer | Related token for a rotation attempt; null for a connectivity test |
| `rotation_id` | nullable integer | Idempotency key for retries of one replacement |
| `destination` | string | Destination snapshot with sensitive query/user-info removed |
| `attempted_at` | timestamp | Server generated |
| `status` | string/enum | Pending, delivered, retrying, failed, or test result |
| `http_status` | nullable integer | Remote status when available |
| `duration_ms` | integer | Non-negative elapsed request time |
| `response_excerpt` | nullable text | First 4 KB maximum; sanitized before display |
| `error_code` | nullable string | Stable local error category; no secret or full exception payload |

Every attempt is retained as history subject to normal account deletion. Delivery retry state is durable; retrying a rotation uses the same replacement secret and identifier.

### ScanToMePolicy (`svc_scan_policy`) and recipient policy

One row per service account plus selected recipient groups:

| Field | Type | Rules |
|---|---|---|
| `service_user_id` | string, primary/unique key | Owning account |
| `enabled` | boolean | False by default; operations denied when false |
| `all_users` | boolean | True by default; if false, require membership in selected groups |

When `all_users=false`, selected group GIDs are stored in a relation table keyed by (`service_user_id`, `group_id`). Group eligibility is checked at request time, not only when policy is saved.

### ScanRecipient (`svc_scan_recipient`)

Per-person private profile values used by Scan to me.

| Field | Type | Rules |
|---|---|---|
| `user_id` | string, primary/unique key | Recipient UID |
| `badge_number_normalized` | nullable string, unique | Private, normalized, unique instance-wide; never included in public profiles or search/share responses |
| `folder_id` | nullable integer | Selected folder node in that person's own files; ownership is verified on each operation |

If no folder is selected, create/reuse a localized `Scans` folder in the recipient's root on first delivery and persist its node ID. A missing/deleted destination returns a clear failure; it does not redirect a scan to a different folder.

## Relationships and lifecycle

- `ServiceAccount` 1—many `ServiceAccountManager`, `ServiceTokenMetadata`, `PairingCode`, `DeliveryAttempt`; 1—0/1 `DeliveryDestination` and `ScanToMePolicy`.
- `ServiceTokenMetadata.token_id` refers to core token data. Revocation and account/global disablement must take effect in the core authentication check immediately.
- `ScanRecipient` is independent of service accounts and retains the person's private badge/folder preferences while eligible service accounts use Scan to me.
- User deletion removes manager assignments and recipient badge/folder preferences using user lifecycle events. When the deleted user was a manager, notify administrators if any affected service account has no remaining individual manager.
- Service-account deletion revokes its core tokens and deletes pairing codes, destination, delivery history, and policy rows. Files remain subject to normal user deletion behavior.
- Instance-wide service-account enablement is stored in core typed system configuration and defaults true. Maximum token lifetime (90 days), manager eligibility (everyone), and delivery enablement (on unless disabled) are stored as typed app configuration.

## Validation and state transitions

- Account creation/conversion is atomic with at least one eligible named user manager. Login denial is effective as soon as the core registry marker is committed; service account creation and conversion require rollback/compensation if app metadata or manager insertion fails.
- Account or instance disablement rejects every credential and pairing request before controller/service mutation or file access.
- Token issue/renewal validates scope and expiry against the account's reachable resources and instance maximum. Revocation updates core token validity immediately.
- Pairing transitions: `usable -> exhausted` on five failures, expiration, or device capacity; no transition restores an old code to usable.
- Delivery rotation transitions: `scheduled -> pending delivery -> delivered` or `retrying -> failed after 24 hours`. Rotation is due every 30 days. The previous token remains valid until `delivered`; then it is revoked. A manager may revoke either token at any point.
- Scan operations authorize the service token, service account state, Scan to me setting, recipient identity and group eligibility, then validate that every target node belongs to that recipient's configured folder before returning data.
- Token expiry notice jobs run seven days before expiry and notify managers in-app and by email. Account review reminders are scheduled from the last explicit manager review plus the current configured maximum token lifetime; automatic token rotation does not modify the review timestamp.
- Audit/activity events use the platform activity and audit channels; do not persist secrets or private badge numbers in event payloads.
