# Data Model: API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by the single migration `zerver/migrations/0819_api_tokens.py` (research D16) and defined in `zerver/models/api_tokens.py`, except where noted. Field names are proposals; the migration is authoritative once written. Types follow Django conventions used in `zerver/models/`.

## Entities

### ApiToken

A credential belonging to exactly one user (the token's user), which may be a person or a bot.

| Field | Type | Notes |
|-------|------|-------|
| `id` | AutoField | Primary key |
| `realm` | FK Realm | Organization; token is valid only in this realm |
| `user_profile` | FK UserProfile | The token's user (FR-004). For approved connections this is the approver when the approver supplies access (FR-022) |
| `requester` | FK UserProfile, nullable | Person who opened the connect link, for connections (FR-022, FR-026) |
| `approver` | FK UserProfile, nullable | Person who approved, when approval was needed (FR-022) |
| `connection_request` | FK ApiTokenConnectionRequest, nullable, unique | Set when the token came from a connection |
| `name` | CharField(60) | Unique per user among active tokens (FR-001). Renameable (FR-052) |
| `kind` | CharField choices | `personal`, `bot`, `connection` |
| `scopes` | ArrayField(CharField) or JSONField | Subset of the nine beta scopes (FR-002) |
| `channel_ids` | ArrayField(Integer), nullable | `null` means no channel limit; a list limits channels (FR-011, FR-012) |
| `secret_hash` | CharField(64), unique, nullable | SHA-256 hex of the full secret (D1). `null` until a connection is claimed (D2) |
| `secret_last4` | CharField(4) | Last four characters for display (FR-006) |
| `previous_secret_hash` | CharField(64), nullable | Only one previous secret is valid (FR-029) |
| `previous_secret_valid_until` | DateTimeField, nullable | Previous secret refused after this time (FR-029, FR-008) |
| `expires_at` | DateTimeField | Required (FR-039). Capped by realm maximum lifetime (FR-040) |
| `revoked_at` | DateTimeField, nullable | Set on revocation, disconnection, deactivation or password change (FR-036 to FR-038) |
| `last_used_at` | DateTimeField, nullable | Updated on authenticated use |
| `rotation_interval_days` | SmallIntegerField, nullable | 1 to 90 (FR-028). `null` means no rotation |
| `next_rotation_at` | DateTimeField, nullable | Computed from `rotation_interval_days` |
| `rotation_hook_url` | URLField, nullable | `https` only (FR-031) |
| `rotation_signing_secret_encrypted` | BinaryField, nullable | Fernet-encrypted HMAC key (D12). Shown once to the user |
| `expiry_reminder_7d_sent_at` | DateTimeField, nullable | Reminder bookkeeping (D13) |
| `expiry_reminder_1d_sent_at` | DateTimeField, nullable | Reminder bookkeeping (D13) |
| `created_at` | DateTimeField | |

**Constraints and indexes**:
- Unique index on `secret_hash` (non-null). This is the authentication lookup (D1, D3).
- Index on `(user_profile_id, revoked_at)` for limit counting (FR-005) and the deactivation and password-change sweeps.
- Index on `(realm_id, kind)` for the organization page (FR-045).
- Check: `expires_at > created_at`.
- Check: `rotation_hook_url` requires `rotation_interval_days`, and both or neither are set in practice (enforced in actions).

**Derived states** (computed, not stored):
- `active`: `revoked_at IS NULL` and `now < expires_at` and `secret_hash IS NOT NULL`.
- `unavailable`: active but a channel in `channel_ids` is archived or deleted (edge case).

### ApiTokenConnectionRequest

A proposal from an app to receive a token.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUIDField | Request identifier returned to the app (FR-016) |
| `realm` | FK Realm | Organization the request targets |
| `app_name` | CharField(60) | Required, at most 60 characters (FR-016, edge case) |
| `scopes` | ArrayField(CharField) | Requested scopes; non-empty unless channels are given (edge case) |
| `channel_ids` | ArrayField(Integer), nullable | Requested channels |
| `requested_expires_at` | DateTimeField | Must be in the future (edge case) |
| `rotation_hook_url` | URLField, nullable | Shown before approval (FR-027) |
| `rotation_interval_days` | SmallIntegerField, nullable | 1 to 90 |
| `poll_secret_hash` | CharField(64) | SHA-256 of the poll secret returned to the app once (FR-016) |
| `status` | CharField choices | `pending`, `needs_approval`, `approved`, `declined`, `claimed`, `expired` (FR-017, FR-023) |
| `opened_by` | FK UserProfile, nullable | User who opened the connect link (requester) |
| `decided_by` | FK UserProfile, nullable | Approver or requester who made the final decision |
| `existing_token` | FK ApiToken, nullable | Set when the request adds access to an existing connection (FR-025) |
| `token` | FK ApiToken, nullable, unique | Set when a token is issued or extended (FR-023) |
| `created_at` | DateTimeField | Expiry of pending requests is `created_at + 24 hours` (FR-017) |
| `decided_at` | DateTimeField, nullable | |
| `claimed_at` | DateTimeField, nullable | |

**Constraints and indexes**:
- Index on `(realm_id, status)` for the approver Requests tab and approver notifications.
- Check: `app_name` length at most 60.

**State transitions**:

```text
pending ──(needs approval)──▶ needs_approval ──(approve)──▶ approved ──(claim)──▶ claimed
   │                              │                            ▲
   ├──(all items within access)───┴──────────────────────────(auto-approve by requester)
   │
   ├──(decline)──▶ declined
   └──(24 h elapsed, not decided)──▶ expired      (also: needs_approval after 24 h → expired)

pending / needs_approval: app may update scopes, channels, expiry, hook (FR-018).
Any other status: update refused.
claimed, declined, expired: terminal.
Double decision (two approvers at once): first decision wins, second is refused (edge case).
```

Auto-approval is a transition from `pending` to `approved` when the requester can grant every item (FR-020).

### ApiTokenActivity

What happened to a token or connection (FR-043). Deleted with its token (FR-042).

| Field | Type | Notes |
|-------|------|-------|
| `id` | AutoField | |
| `token` | FK ApiToken, CASCADE | |
| `event_type` | CharField choices | `created`, `requested`, `approved`, `declined`, `claimed`, `scopes_changed`, `rotated`, `hook_delivered`, `hook_failed`, `revoked`, `disconnected`, `used` |
| `actor` | FK UserProfile, nullable | Who did it (owner, requester, approver, administrator, or system) |
| `ip_address` | GenericIPAddressField, nullable | |
| `details` | JSONField | Non-secret details (status code of hook, old and new scopes). Never secrets (security item 2) |
| `created_at` | DateTimeField | |

Index on `(token_id, created_at)`. Not part of `RealmAuditLog` (FR-046).

### ApiTokenEndpointUsage

Sampled endpoint history (FR-043, FR-044).

| Field | Type | Notes |
|-------|------|-------|
| `token` | FK ApiToken, CASCADE | |
| `endpoint` | CharField | Operation name, such as `messages` GET |
| `hour` | DateTimeField | Truncated to the hour |
| `count` | IntegerField | Requests in that hour, sampled as upserts |
| `last_ip_address` | GenericIPAddressField, nullable | |

Unique on `(token_id, endpoint, hour)`. Rows older than 90 days are removed by the sweep (D15).

### Realm settings (extend `zerver/models/realms.py`)

| Setting | Type | Default | Changeable by |
|---------|------|---------|---------------|
| `can_create_api_tokens_group` | GroupPermissionSetting (`allow_nobody_group=True`, `allow_everyone_group=False`) | Members (FR-047) | Administrators |
| `can_approve_app_connections_group` | GroupPermissionSetting (same options) | Administrators (FR-048) | Owners |
| `api_token_max_lifetime_days` | SmallIntegerField, nullable | `null` = none (FR-040) | Administrators |

Server setting `API_TOKENS_ENABLED` (FR-050) is in `zproject/default_settings.py`, not in the database.

## Relationships

```text
Realm 1───* ApiToken *───1 UserProfile (user_profile)
ApiToken *───0..1 UserProfile (requester), *───0..1 UserProfile (approver)
ApiToken 1───0..1 ApiTokenConnectionRequest
ApiToken 1───* ApiTokenActivity
ApiToken 1───* ApiTokenEndpointUsage
ApiTokenConnectionRequest *───0..1 ApiToken (existing_token), *───0..1 ApiToken (token)
```

## Validation rules (from the spec)

- Name: at most 60 characters (FR-001). Connection `app_name` likewise (edge case).
- Scopes: subset of the nine beta scopes (FR-002). A request with an empty scope list and no channels is refused (edge case).
- Channels: each channel must be accessible to the creating user at creation or change time (FR-013). An archived or deleted channel makes requests refused (edge case).
- Expiry: must be in the future; capped by the realm maximum lifetime (FR-040); the UI offers 7, 30, 90 and 365 days or a date (FR-039). More than 365 days is capped or refused with a message (edge case).
- Rotation: interval 1 to 90 days (FR-028); hook URL `https` (FR-031).
- Limits: 50 active tokens per user and 10 per bot (FR-005).
- Connections from guests are refused (FR-051).

## Access rule (not stored)

For any `zt_` request:

```text
effective access = token.scopes ∩ (token.user_profile's current access)
```

where token scopes must contain the scope the operation declares (D4), and channel access is further limited by `token.channel_ids` when set (D5).
