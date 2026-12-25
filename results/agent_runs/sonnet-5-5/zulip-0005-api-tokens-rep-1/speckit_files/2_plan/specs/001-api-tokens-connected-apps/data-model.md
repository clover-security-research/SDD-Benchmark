# Data Model: API Tokens & Connected Apps

All models live in `zerver/models/api_tokens.py` and are exported from `zerver/models/__init__.py`. Field types are Django types; "indexed" means `db_index=True`. Names are provisional and may be adjusted during implementation for consistency with neighbouring models.

## APIToken

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | Public identifier used in URLs and rotation payloads |
| `realm` | FK Realm | Denormalized for per-realm admin queries; `on_delete=CASCADE` |
| `user` | FK UserProfile | Owner; token acts as this user (FR-003) |
| `requester` | FK UserProfile, null | Set for connections requiring another person's approval |
| `approver` | FK UserProfile, null | Set when approved by an approver |
| `name` | CharField(60) | Non-empty (FR-001, edge case) |
| `kind` | SmallInteger enum | `PERSONAL=1`, `BOT=2`, `CONNECTION=3` |
| `scopes` | ArrayField(Char) | Subset of the nine access types (FR-007), at least one |
| `channel_ids` | ArrayField(Integer), null | Null = no channel limit; empty list is invalid |
| `secret_hash` | CharField(64), unique | SHA-256 hex of the secret (FR-005) |
| `secret_last_four` | CharField(4) | Shown in lists (FR-010) |
| `previous_secret_hash` | CharField(64), null, indexed | Rotation grace |
| `previous_secret_valid_until` | DateTime, null | Exactly 24 h after rotation (FR-027) |
| `expires_at` | DateTime, null | Capped by `Realm.api_token_max_lifetime_days` at create and edit (FR-036) |
| `revoked_at` | DateTime, null | Set on revoke/disconnect; removal after 30 days (FR-039) |
| `date_created` | DateTime | |
| `last_used` | DateTime, null | Written ≤ once/min (FR-042) |
| `rotation_interval_days` | SmallInteger, null | 1–90 (FR-027) |
| `next_rotation_at` | DateTime, null, indexed | Driven by `process_api_tokens` |
| `rotation_destination_url` | TextField, null | `https` only (FR-030) |
| `signing_secret` | CharField, null | Per-token HMAC key; shown once; must be recoverable server-side so it is stored as-is (like outgoing webhook tokens) |
| `delivery_attempts` | SmallInteger | 0 when idle |
| `delivery_next_attempt_at` | DateTime, null, indexed | Retry schedule (R11) |
| `pending_delivery_secret` | Text, null | Encrypted new secret awaiting successful delivery; cleared on success or after final failure |
| `reminder_7d_sent_at`, `reminder_1d_sent_at` | DateTime, null | Idempotent reminders (FR-040) |

**Constraints / indexes**: `UNIQUE(secret_hash)`; index `(realm, revoked_at)`; index `(user, revoked_at)`; check that `scopes` is non-empty. "Active" = `revoked_at IS NULL` and (`expires_at IS NULL` or `expires_at > now`); the 50/10 per-user limit (FR-002) counts active rows inside a transaction holding a row lock on the user to prevent races.

**Validation rules**
- Owner must not be a guest for kinds PERSONAL/CONNECTION (FR-011); bots: limit 10.
- Each channel must be accessible by the owner when set (FR-013); deleted/inaccessible channels are ignored at request time (no access granted).
- `rotation_interval_days` in 1..90; destination only valid with rotation configured or with a connection request that supplies one.
- Name 1–60 characters, whitespace-trimmed.
- A token can never create/edit/approve (enforced in views, not the model).

**State transitions**

```text
active --rotate--> active (new secret_hash; old kept as previous_* for 24h)
active --expire--> inactive (time-based, no write required)
active --revoke/disconnect/owner deactivated/password changed--> revoked
revoked --30 days (connections: immediately removed)--> deleted (cascade to activity)
```

## APITokenConnectionRequest

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `public_id` | CharField(32), unique | Random identifier returned to the app and used in the connect link |
| `realm` | FK Realm | |
| `app_name` | CharField(60) | FR-017 |
| `scopes` | ArrayField(Char) | |
| `channel_ids` | ArrayField(Integer), null | |
| `requested_expiry_days` or `expires_at` | | Requested expiry; capped at approval |
| `rotation_destination_url`, `rotation_interval_days` | optional | Copied to the token on approval |
| `polling_secret_hash` | CharField(64) | Non-reversible (FR-017) |
| `status` | enum | `PENDING`, `NEEDS_APPROVAL` (asked an administrator), `APPROVED`, `DECLINED`, `CLAIMED`, `EXPIRED` |
| `version` | IntegerField | Incremented on each amendment; approval must quote it (FR-019) |
| `requester` | FK UserProfile, null | Set when a user opens/asks |
| `approver` | FK UserProfile, null | |
| `extends_token` | FK APIToken, null | FR-024 |
| `token` | OneToOne APIToken, null | Result of approval |
| `encrypted_secret` | Text, null | Held only between approval and claim (research R7) |
| `date_created`, `date_decided` | DateTime | Expires 24 h after creation (FR-020); checked at use |
| `submitter_ip` | GenericIPAddress | Rate limiting/audit |

**State transitions**

```text
PENDING --user clicks Connect (can grant all)--> APPROVED
PENDING --user asks administrator--> NEEDS_APPROVAL --approver approves--> APPROVED
PENDING/NEEDS_APPROVAL --approver or user declines--> DECLINED
PENDING/NEEDS_APPROVAL --24h--> EXPIRED
APPROVED --first poll with correct secret--> CLAIMED  (atomic, exactly once; clears encrypted_secret)
APPROVED --24h unclaimed--> EXPIRED (token revoked, secret cleared)
```

Amendment is allowed only in `PENDING`/`NEEDS_APPROVAL`, increments `version`, and returns to `PENDING` if a prior ask was open only when the amendment adds access (approvers re-review).

## APITokenActivityEvent

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `token` | FK APIToken, `CASCADE` | History is deleted with the token (FR-039) |
| `event_type` | enum | created, requested, approved, claimed, access_changed, rotated, delivery_succeeded, delivery_failed, revoked, used |
| `acting_user` | FK UserProfile, null | |
| `ip_address` | GenericIPAddress, null | |
| `operation` | CharField, null | Route name for `used` events |
| `details` | JSON, null | e.g. delivery status code, truncated response |
| `date_created` | DateTime, indexed | Retained 90 days |

For connection requests that never yield a token (declined/expired), request-level events are recorded in the request row's status/timestamps only.

## Realm additions

| Field | Type | Default |
|---|---|---|
| `can_create_api_tokens_group` | FK UserGroup (`GroupPermissionSetting`) | Members system group |
| `can_approve_api_token_connections_group` | FK UserGroup | Administrators system group |
| `api_token_max_lifetime_days` | PositiveSmallInteger, null | null (none); allowed 30/90/180/365 |

Server-level: `API_TOKENS_ENABLED` setting (not a model field).

## RequestNotes addition

`api_token: APIToken | None` — set by authentication; read by scope enforcement, channel limits, activity sampling, and the session-only guard.

## Relationships

```text
Realm 1─* APIToken *─1 UserProfile (owner)
APIToken *─0..1 UserProfile (requester), *─0..1 UserProfile (approver)
APIToken 1─* APITokenActivityEvent
Realm 1─* APITokenConnectionRequest *─0..1 UserProfile (requester, approver)
APITokenConnectionRequest 0..1─0..1 APIToken (result) ; *─0..1 APIToken (extends)
```

## Migration notes

One migration for the three tables and one for realm columns with a backfill setting the two group fields to the correct system groups per realm (follow `docs/subsystems/schema-migrations.md` and the migration of the most recent realm group setting). No data migration for existing API keys (spec: "existing keys are untouched"). Table creation is non-destructive and safe to deploy ahead of the code.
