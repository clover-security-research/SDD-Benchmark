# Data Model

## APIToken (`zerver_apitoken`)
| Field | Notes |
|-------|-------|
| id, realm FK | realm denormalized for admin listing |
| user FK | token's user (acts as); for approver-as-user connections this is the approver |
| kind | `personal` / `bot` / `connection` |
| name | ≤ 60 chars |
| scopes | array of catalog scopes (validated against `APIToken.SCOPES`) |
| channel_ids | nullable int array; null = unrestricted; DMs excluded when non-null |
| secret_hash (unique, indexed), last_four | SHA-256 of `zt_…` secret |
| previous_secret_hash, previous_secret_valid_until | rotation grace (24h) |
| expires_at | required; ≤ realm max lifetime (365d absolute cap) |
| rotation_interval_days (1–90, nullable), next_rotation_at | |
| hook_url (https, nullable), hook_signing_secret (encrypted) | signing secret shown once |
| hook_pending_approval | requested hook inactive until approval |
| requested_by FK (nullable), approved_by FK (nullable) | |
| date_created, last_used_at, revoked_at (nullable), removed_at (nullable) | |
| reminder_7d_sent, reminder_1d_sent | idempotent reminders |

Constraints: partial unique on `(user, name)` for active tokens is NOT required; counts of active
tokens enforced in actions (50/user, 10/bot) under a user row lock.
State: active → (rotated-secret grace) → expired | revoked → removed (30d, immediately for
connections; approval/revocation events retained 1 year).

## APITokenConnectionRequest
| Field | Notes |
|-------|-------|
| id, public_id (unique), realm FK | |
| polling_secret_hash | SHA-256 |
| app_name (≤ 60, untrusted), scopes, channel_ids, requested_expires_in/at, hook_url | |
| status | pending, needs_approval, approved, declined, claimed, expired |
| version | incremented on update; approvals must match |
| requester FK, approver FK, token FK (nullable), existing_token FK (nullable, for extra access) | |
| pending_secret_encrypted | cleared at claim |
| expires_at (24h), date_created, decided_at, claimed_at | |

Transitions: pending → needs_approval (ask) → approved | declined; pending → approved (self);
approved → claimed; any non-terminal → expired.

## APITokenEvent
token FK (nullable after removal for retained approval/revocation records), realm FK, event_type
(created, requested, approved, claimed, scopes_changed, rotated, hook_delivered, hook_failed,
revoked, used), actor FK, ip_address, endpoint, extra_data JSON, event_time. Indexes on
`(token, event_time)` and `(event_type, event_time)` for purges.

## Realm additions
`can_create_api_tokens_group`, `can_approve_api_token_connections_group` (UserGroup FKs),
`api_token_max_lifetime_days` (nullable int).

## Scope catalog
`messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`,
`users:read`, `users:manage`, `organization:manage`, `uploads:read`.
