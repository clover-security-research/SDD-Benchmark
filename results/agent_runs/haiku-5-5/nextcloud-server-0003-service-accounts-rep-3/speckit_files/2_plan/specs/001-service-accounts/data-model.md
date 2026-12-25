# Data Model: Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Table names follow Nextcloud's `oc_` prefix. Entities marked *(core)* use existing storage, and
the fields listed are the only additions. Column types follow the conventions in
`core/Migrations` (`string` with length, `bigint` for timestamps as Unix seconds, `boolean`).

## Entities

### Service account (`oc_service_accounts`)

The ordinary Nextcloud user is unchanged. This table holds the feature state for it, keyed by
the user ID. The service-account flag itself is the user config value `core`/`service_account`
(research decision 2), so login checks do not read this table.

| Field | Type | Notes |
|-------|------|-------|
| `uid` | string(64), primary key | Nextcloud user ID (the account name) |
| `state` | string(16) | `active` or `disabled` (FR-011) |
| `description` | string(512), nullable | Shown in the sharing dialog (FR-004) |
| `scan_to_me_enabled` | boolean, default false | FR-029 |
| `scan_to_me_policy` | string(16) | `everyone` (default) or `groups` (FR-029) |
| `scan_to_me_groups` | text (JSON list of group IDs), nullable | Used when policy is `groups` |
| `delivery_address` | string(2048), nullable | FR-021; must be `https` or `http` URL |
| `delivery_set_by_type` | string(16), nullable | `person` or `integration` (FR-028) |
| `delivery_set_by_uid` | string(64), nullable | Person who set it, or the token owner for an integration |
| `delivery_set_at` | bigint, nullable | |
| `last_rotation_at` | bigint, nullable | Set on each rotation (FR-022) |
| `next_rotation_at` | bigint, nullable | `last_rotation_at + 30 days` while a delivery address is set |
| `created_by` | string(64) | Creator (admin or delegated admin) |
| `created_at` | bigint | |

Indexes: `(state, next_rotation_at)` for `RotationJob`.

### Manager (`oc_service_managers`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, auto-increment, primary key | |
| `service_uid` | string(64), foreign key to `oc_service_accounts.uid`, on delete cascade | |
| `principal_type` | string(8) | `user` or `group` (spec Key Entities: a manager is a user or a group) |
| `principal_id` | string(64) | User or group ID |
| `created_by` | string(64) | |
| `created_at` | bigint | |

Unique index: `(service_uid, principal_type, principal_id)`.

Validation:

- At least one manager with `principal_type = user` (FR-001). Checked on create, convert, and when a manager is removed.
- If the last user manager is removed or deleted, the account stays active and administrators and delegated admins are notified (FR-039, spec edge case).

### Service token (`oc_service_tokens`) *(metadata; the credential is `oc_authtoken`)*

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, primary key | |
| `authtoken_id` | bigint, unique, foreign key to `oc_authtoken.id`, on delete cascade | The credential |
| `service_uid` | string(64), foreign key, on delete cascade | |
| `created_by` | string(64) | Manager, administrator, or `pairing:<code id>` for paired devices |
| `lifetime_days` | integer | Lifetime used for renewals (FR-010) |
| `device_name` | string(128), nullable | Set for paired tokens (FR-015, FR-009) |
| `pairing_code_id` | bigint, nullable, foreign key to `oc_service_pairing_codes.id` | |
| `reminded_at` | bigint, nullable | Set when the 7-day reminder was sent (FR-013); cleared on renewal |

The credential fields (name, scope, expiry, last-used time, last IP) are read from `oc_authtoken`:

| Requirement | Source |
|-------------|--------|
| name | `oc_authtoken.name` |
| scope | `oc_authtoken.scope` via `TokenScopes` |
| expiry | `oc_authtoken.expires` |
| last-used time | `oc_authtoken.last_activity` |
| last IP | `oc_authtoken.last_remote_ip` (new, core migration; research decision 6) |

Validation:

- Expiry is `now + min(requested lifetime, instance maximum)` (FR-007, FR-042, spec User Story 3 scenario 6).
- Paired token: lifetime is the instance maximum and scope is the account default (FR-015).

### Pairing code (`oc_service_pairing_codes`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, primary key | |
| `service_uid` | string(64), foreign key, on delete cascade | |
| `code_hash` | string(255) | `IHasher` hash of the 6-digit code (FR-014); never stored in clear |
| `device_limit` | integer, 1 to 50 | FR-014 |
| `devices_paired` | integer, default 0 | Incremented by conditional update (FR-019) |
| `wrong_attempts` | integer, default 0 | Incremented by conditional update; limit 5 (FR-016) |
| `state` | string(16) | `active`, `used_up`, `fully_used`, `expired`, `replaced` |
| `expires_at` | bigint | `created_at + 7 days` (FR-014) |
| `created_by` | string(64) | |
| `created_at` | bigint | |

Indexes: `(service_uid, state)`.

Validation:

- `devices_paired <= device_limit` at all times (SC-005). Enforced by the conditional update and by a check constraint where the database supports it.
- `wrong_attempts` reaching 5 sets `state = used_up` and notifies managers (FR-016).
- A code with `devices_paired = device_limit` is `fully_used`.
- "Replace code" (FR-017) only applies when the current code is `used_up` or `expired`. The old code is set to `replaced` and a new code is created in the same transaction.

### Delivery address *(attributes on `oc_service_accounts`)*

Covered by the `delivery_*` fields above. Change is recorded in activity and in the audit log (FR-028).

### Rotation (`oc_service_rotations`)

Pending replacement of one token whose new value has not been delivered yet (research decision 8).

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, primary key | |
| `service_uid` | string(64), foreign key, on delete cascade | |
| `old_authtoken_id` | bigint | Stays valid until delivery succeeds (FR-024) |
| `new_authtoken_id` | bigint | Valid only once delivered |
| `new_token_encrypted` | text | `ICrypto` encrypted new token value; removed on success |
| `state` | string(16) | `pending`, `delivered`, `failed` |
| `attempts` | integer, default 0 | |
| `next_attempt_at` | bigint | Backoff schedule (research decision 8) |
| `first_failed_at` | bigint, nullable | 24-hour window (FR-024) |
| `created_at` | bigint | |

### Delivery log entry (`oc_service_delivery_log`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, primary key | |
| `service_uid` | string(64), foreign key, on delete cascade | |
| `trigger` | string(16) | `rotation`, `retry`, `test` (FR-025) |
| `address` | string(2048) | Address at the time of the attempt (FR-026) |
| `attempted_at` | bigint | |
| `http_status` | integer, nullable | Null on transport failure |
| `duration_ms` | integer | |
| `response_excerpt` | text | First 4 KB of the response body (FR-026) |

Retention: 90 days, purged by `CleanupJob`. Deleting the account deletes its entries (FR-038).

### Scans folder *(user config)*

Stored as user config `service_accounts`/`scans_folder` for each person. Default `/Scans`, created at first delivery (FR-031). Must be a folder in the person's own files; validated on save.

### Badge number (`oc_service_badges` and profile property)

| Field | Type | Notes |
|-------|------|-------|
| `uid` | string(64), primary key | Person |
| `badge` | string(64), unique | FR-033 |

Profile property `badge` (`IAccountManager`), default scope `v2-private` (FR-034).

## Relationships

- Service account 1 to many managers, tokens, pairing codes, rotations and delivery log entries.
- Service token 1 to 1 with `oc_authtoken`; many service tokens may come from one pairing code.
- Rotation references two `oc_authtoken` rows (old and new) and is removed when delivery succeeds.
- Person 1 to 1 with badge number and Scans folder setting; a person may be a manager of many service accounts.

## State transitions

### Service account

```text
           create
  (none) ─────────────► active ◄───────────────┐
                          │  disable          │ enable
                          ▼                   │
                       disabled ──────────────┘
  active or disabled ──► (deleted: tokens, codes, log removed; files follow account rules)
```

- Disabling: all tokens refused; pending deliveries cancelled; revoked tokens stay revoked on re-enable (FR-011).
- Disabled accounts still appear in the Accounts list (spec edge case for disabling the feature).

### Pairing code

```text
 active ──wrong attempts = 5──► used_up ──replace (manager)──► replaced
   │                              ▲
   ├──devices_paired = limit──► fully_used
   └──expires_at passed──► expired ──replace (manager)──► replaced
```

Once `used_up`, `fully_used`, or `expired`, no further pairing is accepted, even for a correct code (FR-016, US4 scenario 4).

### Token (credential lifecycle)

```text
 issued/paired ──► active ──renew (manager)──► active (expires = now + lifetime)
   │                 │
   │                 ├──expires passed──► expired ──renew──► active
   │                 ├──revoke──► revoked (row removed; refused immediately)
   │                 ├──account disabled──► refused (row kept; refused until account enabled, but never restored once revoked)
   │                 └──rotation delivered──► superseded (old row removed)
```

### Rotation

```text
 due ──► pending ──delivery 2xx──► delivered (old token removed, new token active)
              │
              ├──failure──► pending (backoff)
              └──24 h failing──► failed (managers notified; old token keeps its original expiry)
```

## Validation rules from requirements

| Rule | Requirement | Where enforced |
|------|-------------|----------------|
| Name, display name, description, one user manager | FR-001 | `ServiceAccountService::create` |
| No password, no interactive login | FR-002, SC-003 | Login chain check and app-password guards (research decision 2) |
| Token value shown once | FR-008 | `TokenService::issue` returns the value only to the response |
| Expiry capped at instance maximum | FR-007, FR-042 | `TokenService::issue` |
| Pairing code 6 digits, 7 days, 1 to 50 devices | FR-014 | `PairingService::create` |
| Pairing code stored hashed | FR-014 | `PairingService` with `IHasher` |
| 5 wrong attempts ends the code | FR-016 | Conditional update in `PairingService::attempt` |
| Devices never exceed the limit | FR-019, SC-005 | Conditional update in `PairingService::pair` |
| Badge unique | FR-033 | Unique index on `oc_service_badges.badge` |
| Scans never overwrite | FR-032 | `ScanService` unique name |
| No partial scan visible | FR-036 | `.part` file then rename |
| Redirects at most 3, any 2xx succeeds | FR-023 | `DeliveryService` client options |
| Response excerpt at most 4 KB | FR-026 | `DeliveryService` truncation |
