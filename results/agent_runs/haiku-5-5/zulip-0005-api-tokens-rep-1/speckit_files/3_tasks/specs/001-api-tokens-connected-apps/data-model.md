# Data Model: API Tokens & Connected Apps

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's Key Entities section. Field names are proposals for the
implementation phase and follow the conventions of `zerver/models/`. Models go in a new module,
`zerver/models/api_tokens.py`, with one schema migration.

## Entities

### ApiToken

A credential that acts as one user (its `owner`). Covers personal tokens, bot tokens and the
token created by a connection.

| Field | Type | Notes |
|---|---|---|
| `id` | integer, PK | |
| `realm` | FK `Realm` | Tokens are per organization (spec Assumptions). |
| `owner` | FK `UserProfile` | The user the token acts as. The approver when approval was needed (FR-028). |
| `kind` | small int enum | `PERSONAL`, `BOT`, `CONNECTION`. |
| `name` | varchar(60) | FR-001. Refused above 60 characters. |
| `secret_hash` | char(64), unique | SHA-256 hex of the current secret (R1). |
| `secret_last_four` | char(4) | Shown in the list (FR-005). |
| `previous_secret_hash` | char(64), nullable | Set on rotation (FR-035). |
| `previous_secret_valid_until` | timestamp, nullable | Exactly 24 hours after rotation. |
| `scopes` | set of scope names | Stored as a bitmask or a sorted array, to be fixed in implementation. Non-empty (FR-001). |
| `channels_limited` | boolean | `False` means all channels the owner can access (spec Assumptions). |
| `expires_at` | timestamp, nullable | `NULL` means no expiry, allowed only when no maximum lifetime is set (FR-051). |
| `created_by` | FK `UserProfile` | Who created it. |
| `approved_by` | FK `UserProfile`, nullable | Set for connections that needed approval. |
| `requester` | FK `UserProfile`, nullable | Connections only (FR-028). |
| `app_name` | varchar(60), nullable | Connections only. |
| `last_used_at` | timestamp, nullable | Updated at most once per minute (R7). |
| `revoked_at` | timestamp, nullable | Set on revocation; the next request is refused (FR-044). |
| `rotation_interval_days` | smallint, nullable | 1 to 90 (FR-033). `NULL` means no rotation. |
| `rotation_hook_url` | text, nullable | `https` only (FR-034). |
| `rotation_signing_secret_encrypted` | bytes, nullable | Encrypted at rest (R4). |
| `next_rotation_at` | timestamp, nullable | Read by the scheduler. |
| `created_at`, `updated_at` | timestamp | |

**Constraints**:
- At most 50 active tokens per human owner and 10 per bot owner (FR-009). Enforced in the action,
  with a database check where practical.
- Unique `secret_hash`.
- `requester` and `approved_by` are set only when `kind = CONNECTION`.
- `channels_limited = True` requires at least one `ApiTokenChannel` row.

**Indexes**: unique on `secret_hash`; partial index on `previous_secret_hash` where not null;
index on `(realm_id, owner_id)` for list pages; index on `next_rotation_at` where not null; index
on `(expires_at)` for reminders.

### ApiTokenChannel

The channel list of a channel-limited token (FR-012 to FR-015).

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK `ApiToken` | |
| `stream` | FK `Stream` | Channel the token may use. |

Unique on `(api_token, stream)`. Removing a row takes effect on the next request (FR-015), because
the token cache is invalidated on change (R3). Rows for a removed or privatized channel are
ignored at request time, so a token loses access without a background job (Edge Cases).

### ConnectionRequest

A proposal from an app for access to an organization (spec Key Entities).

| Field | Type | Notes |
|---|---|---|
| `id` | integer, PK | Returned as the request identifier (FR-020). |
| `realm` | FK `Realm` | |
| `app_name` | varchar(60) | FR-019. |
| `poll_secret_hash` | char(64) | SHA-256 of the poll secret known only to the app (FR-020, FR-026). |
| `requested_scopes` | set of scope names | Replaceable while pending (FR-025). |
| `requested_channels` | many-to-many `Stream` | Replaceable while pending. |
| `requested_expires_at` | timestamp, nullable | |
| `requested_rotation_interval_days` | smallint, nullable | |
| `requested_rotation_hook_url` | text, nullable | `https` only (FR-034). |
| `state` | small int enum | `PENDING`, `NEEDS_APPROVAL`, `APPROVED`, `DECLINED`, `CLAIMED`, `EXPIRED`. |
| `needs_approval_items` | JSON | The scopes and channels beyond the current user's access (FR-023). |
| `requester` | FK `UserProfile`, nullable | Set when a signed-in user opens the connect screen. |
| `approver` | FK `UserProfile`, nullable | Set on approval or decline. |
| `expires_at` | timestamp | Created time plus 24 hours (FR-024). Overridable by an approver (FR-030). |
| `api_token` | FK `ApiToken`, nullable | Set on approval. |
| `claimed_at` | timestamp, nullable | Set when the token is delivered once (FR-026). |
| `existing_connection` | FK `ApiToken`, nullable | Set for FR-027 requests that add access to an existing connection. |
| `created_at`, `updated_at` | timestamp | |

**State transitions**:

```text
(start)      -> PENDING          (app starts a request; FR-019)
PENDING      -> NEEDS_APPROVAL   (signed-in user with items beyond their access)
PENDING      -> APPROVED         (signed-in user with full access clicks Connect; FR-022)
NEEDS_APPROVAL -> APPROVED       (approver approves; FR-030)
NEEDS_APPROVAL -> DECLINED       (approver declines; FR-030)
APPROVED     -> CLAIMED          (app polls and receives the token once; FR-026)
PENDING | NEEDS_APPROVAL -> EXPIRED  (24 hours with no decision; FR-024)
```

Rules:
- Updates from the app (FR-025) are allowed only in `PENDING` and `NEEDS_APPROVAL`. In
  `APPROVED` or `CLAIMED`, the update is refused and the app is told to submit a new request for
  the existing connection (US7, FR-027).
- An approver cannot approve an `EXPIRED`, `DECLINED` or `CLAIMED` request (FR-032). The check
  runs in the same transaction as the state change.
- The token secret is returned by the poll only in the `APPROVED` to `CLAIMED` transition, inside
  one transaction, so a second poll cannot obtain it again (FR-026, US3 scenario 6).

### ApiTokenActivity

A record of something that happened to a token (spec Key Entities). Kept separate from
`RealmAuditLog` by design (FR-055).

| Field | Type | Notes |
|---|---|---|
| `id` | integer, PK | |
| `api_token` | FK `ApiToken`, nullable | Null for events before a token exists, such as `REQUESTED` and `DECLINED`. |
| `connection_request` | FK `ConnectionRequest`, nullable | Set for connection events, so they are visible before approval. |
| `realm` | FK `Realm` | For organization-wide queries (FR-047). |
| `event_type` | small int enum | `CREATED`, `REQUESTED`, `APPROVED`, `DECLINED`, `CLAIMED`, `SCOPES_CHANGED`, `ROTATED`, `HOOK_DELIVERED`, `HOOK_FAILED`, `REVOKED`, `EXPIRED`, `USED` (sampled). |
| `acting_user` | FK `UserProfile`, nullable | Who did it. |
| `event_time` | timestamp | |
| `endpoint` | varchar, nullable | Only for `USED`. |
| `ip_address` | inet, nullable | Only for `USED`. |
| `extra_data` | JSON | Event-specific detail, such as the hook response code. |

**Retention**: `USED` rows are deleted after 90 days (FR-048). Other rows are kept until the token
row is removed.

**Sampling**: `USED` rows are written at most once per (token, endpoint, IP address, hour) (R7).

### Realm and server settings

| Setting | Where | Default | Rule |
|---|---|---|---|
| `can_create_api_tokens_group` | `Realm` (`GroupPermissionSetting`) | Members | Only administrators change it (FR-056). |
| `can_approve_app_connections_group` | `Realm` (`GroupPermissionSetting`) | Administrators | Only owners change it (FR-057). |
| `max_api_token_lifetime_days` | `Realm`, nullable integer | none | One of 30, 90, 180, 365 or none (FR-051). Administrators only (FR-058). |
| `API_TOKENS_ENABLED` | `zproject/default_settings.py` | True | Server switch (FR-059). |
| `API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS` | `zproject/default_settings.py` | False | Operator switch for private hook addresses (R5). |

## Relationships

```text
Realm 1 ── * ApiToken ── * ApiTokenChannel ── * Stream
UserProfile (owner) 1 ── * ApiToken
UserProfile (requester / approver / created_by) ── ApiToken, ConnectionRequest
ConnectionRequest * ── 0..1 ApiToken   (set on approval)
ApiToken 1 ── * ApiTokenActivity
```

## Migration plan

1. **Schema migration (one file)**: create `ApiToken`, `ApiTokenChannel`, `ConnectionRequest`,
   `ApiTokenActivity`; add the three realm fields. All new, all nullable or defaulted, so the
   migration is additive and runs without locking large existing tables.
2. **No data migration**: existing API keys are unchanged, and no existing row is rewritten
   (FR-061). The Full access key is a presentation of `UserProfile.api_key` with every scope, not
   a stored token row.
3. **Rollout**: the migration can run before the server switch is enabled. With
   `API_TOKENS_ENABLED = False` the new tables are unused.
4. **Review**: database migrations are a "pause and discuss" item in `AGENTS.md`. The migration
   follows `docs/subsystems/schema-migrations.md`. It needs review before it is merged.

## Validation rules (from the spec)

- Name: at most 60 characters, not empty (FR-001).
- Scopes: non-empty, from the nine-scope catalog (FR-001, FR-002). No implied scopes (spec
  Assumptions).
- Channel list: every channel must be accessible to the owner at save time (FR-014).
- Expiry: capped at the realm's maximum lifetime when set (FR-051).
- Rotation interval: 1 to 90 days (FR-033). Hook URL: `https` only (FR-034).
- App name: at most 60 characters, refused otherwise (Edge Cases).
- Connection requests: expire 24 hours after creation (FR-024).
