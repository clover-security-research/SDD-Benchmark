# Data Model: API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Date**: 2026-12-24
**Inputs**: [spec.md](spec.md) Key Entities and FR-001 to FR-065; [research.md](research.md) R1 to R15.

The model adds three tables and two realm settings. It changes no existing
table. The full-access key stays on `UserProfile.api_key` (R3, FR-064).

## Entities

### ApiToken

A credential that acts as one user. Covers personal tokens, bot tokens and
connection tokens. The spec's "kind" is the `kind` field.

| Field | Type | Notes |
|---|---|---|
| `id` | integer PK | |
| `realm` | FK Realm | Connections are per organization (spec Assumptions). |
| `user` | FK UserProfile | The token's user (FR-004). For an approved connection that needed more access, this is the approver (FR-034). |
| `requester` | FK UserProfile, nullable | Set for connections. Recorded so the requester can manage the connection (FR-010). |
| `approver` | FK UserProfile, nullable | Set for connections. |
| `connection_request` | FK ConnectionRequest, nullable, unique | Set for connection tokens. |
| `kind` | enum: `personal`, `bot`, `connection` | |
| `name` | varchar(60) | FR-002. Validated in the model and the API. |
| `secret_hash` | char(64), unique, indexed | SHA-256 of the current secret (R1). Null until the secret is minted (R5). |
| `previous_secret_hash` | char(64), nullable | Set by rotation (FR-040). |
| `previous_secret_valid_until` | datetime, nullable | End of the 24-hour overlap. |
| `expires_at` | datetime, nullable | User-chosen expiry, capped at the organization maximum at request time (R12). |
| `revoked_at` | datetime, nullable | Set on revocation, deactivation, password change, or disconnection. Rows are deleted 30 days after this (FR-055). |
| `rotation_interval_days` | smallint, nullable | 1 to 90 (FR-039). Null means rotation is off. |
| `next_rotation_at` | datetime, nullable | Indexed for the scheduled job. |
| `rotation_hook_url` | varchar, nullable | HTTPS only (FR-039). Validated on save and on each redirect (R9). |
| `rotation_signing_secret_encrypted` | bytes, nullable | Encrypted (R8). Shown once when rotation is turned on (FR-041). |
| `pending_delivery_secret_encrypted` | bytes, nullable | The rotated secret, held only until the hook accepts it or retries are exhausted (R8, R9). |
| `last_used_at` | datetime, nullable | Updated on the sampling cadence (R15). |
| `created_at` | datetime | |

**Indexes**: unique on `secret_hash`; `(realm_id, user_id)` for "my tokens"
lists; `(realm_id)` for the administrator list; partial index on
`next_rotation_at` where rotation is on.

**Constraints**

- `kind = connection` implies `connection_request` is set. `kind` is
  `personal` or `bot` otherwise (FR-001, FR-002).
- `rotation_interval_days` is null or within 1 to 90 (FR-039).
- `rotation_hook_url` is null or starts with `https://` (FR-039).
- At most 50 non-revoked tokens per personal user and 10 per bot (FR-003). This
  is enforced in the action under a row lock on the owning user, not only by a
  database constraint, because the limit is a count across rows.

**Validation rules**

- Scopes come from the catalog in FR-011 only. Scopes are stored in
  `ApiTokenScope` (below), one row per scope, so an unknown scope cannot be stored.
- A channel list is stored in `ApiTokenChannel` (below). A token with no channel
  rows has no channel limit. A channel limit must contain at least one channel;
  a limit that would be empty is refused at creation, so "no channels" cannot
  be stored by accident. This follows the spec's reading that a channel list
  restricts access (FR-020).
- Every channel in the list must be accessible to the token's user when the list
  is created or changed (FR-022, spec Assumptions "Channel list changes").

**State**

```text
created (secret null, not yet claimed)  --claim-->  active
active  --rotate-->  active (new hash; previous_* set for 24 h)
active  --revoke / disconnect / deactivate user / password change-->  revoked
active  --expiry passes (effective expiry, R12)-->  expired (refused, not stored)
revoked  --30 days (FR-055)-->  deleted with its activity
```

Expired tokens are refused on each request by the effective-expiry check. They
are not stored as a state change, so no job is needed for expiry itself.
Expiry reminders are sent by a scheduled job at 7 and 1 days before
`expires_at` (FR-062).

### ApiTokenScope

| Field | Type | Notes |
|---|---|---|
| `token` | FK ApiToken, cascade | |
| `scope` | enum | One of the nine catalog values in FR-011. |

**Unique**: `(token_id, scope)`. An approved connection that gains scopes
(FR-038) adds rows here and keeps `ApiToken.secret_hash` unchanged.

### ApiTokenChannel

| Field | Type | Notes |
|---|---|---|
| `token` | FK ApiToken, cascade | |
| `stream` | FK Stream | A channel, never a direct message (FR-021). |

**Unique**: `(token_id, stream_id)`. Deleting or archiving a channel drops its
row from effective access immediately (spec edge case). The access check also
treats an archived or deleted channel as absent, so the row does not need to be
removed in the same transaction.

### ConnectionRequest

A proposal from an app. Not a credential by itself (FR-025).

| Field | Type | Notes |
|---|---|---|
| `id` | random identifier, unique | The request identifier returned to the app (FR-027). Not a sequential integer. |
| `realm` | FK Realm | Taken from the subdomain of the request. |
| `app_name` | varchar(60) | FR-026. |
| `requested_expiry` | datetime, nullable | |
| `rotation_hook_url` | varchar, nullable | HTTPS only. Shown on the approval screen before any token is issued (FR-030, spec Assumptions). |
| `rotation_interval_days` | smallint, nullable | |
| `check_secret_hash` | char(64) | SHA-256 of the check-in secret (R5). |
| `status` | enum | `pending`, `needs_approval`, `approved`, `declined`, `claimed`, `expired` (spec Key Entities). |
| `parent_token` | FK ApiToken, nullable | Set when the request asks for more access on an existing connection (FR-038). |
| `requester` | FK UserProfile, nullable | Set when a signed-in user first opens the request as a requester. |
| `approver` | FK UserProfile, nullable | |
| `token` | FK ApiToken, nullable, unique | Set on approval (R5). |
| `expires_at` | datetime | `created_at + 24 h` (FR-029). For an approved request, see R6. |
| `created_at`, `decided_at`, `claimed_at` | datetime, nullable | |

**Indexes**: unique on `id`; `(realm_id, status)` for the Requests tab and for
the per-realm pending cap (R7); `expires_at` for the cleanup job.

**State**

```text
pending  --user with access clicks Connect-->  approved
pending  --user lacks access, clicks Ask an administrator-->  needs_approval
needs_approval  --approver approves-->  approved
needs_approval  --approver declines-->  declined
approved  --first check by the app (conditional update)-->  claimed
pending / needs_approval  --24 h-->  expired
approved  --24 h without a claim (R6)-->  expired (token revoked)
```

Every transition that depends on the current status is a conditional update
(`WHERE status = <expected>`) so two requests cannot both win the same
transition. The claim transition is the one that hands out the secret (R5), so
it must be exactly-once.

**Edits while pending**: FR-028 lets the app change scopes, channels and other
details while the status is `pending` or `needs_approval`. Any other status
refuses the edit (spec User Story 8, scenario 2).

### ApiTokenActivityEvent

Kept separate from `RealmAuditLog` (FR-054).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `token` | FK ApiToken, nullable, cascade | Null once the connection request is the only record (for example, a declined request with no token). |
| `connection_request` | FK ConnectionRequest, nullable | |
| `event_type` | enum | `created`, `requested`, `approved`, `claimed`, `scopes_changed`, `rotated`, `hook_delivered`, `hook_failed`, `revoked`, `api_call` (FR-052). |
| `acting_user` | FK UserProfile, nullable | |
| `ip_address` | inet, nullable | Set for `api_call` and for connection requests. |
| `endpoint` | varchar, nullable | Set for `api_call` only. |
| `details` | json | Status code and bounded response body for hook events (FR-044); scopes and channel counts for `scopes_changed`. |
| `event_time` | datetime | Indexed with `token_id`. |

**Retention**: deleted with the token (FR-055). `api_call` rows are sampled
(R15).

## Realm settings

Added to `Realm` (`zerver/models/realms.py`):

| Field | Type | Default | Who can change it |
|---|---|---|---|
| `can_create_api_tokens_group` | GroupPermissionSetting | Members (FR-056) | Administrators only (FR-056). |
| `can_approve_connection_requests_group` | GroupPermissionSetting | Administrators (FR-057) | Owners only (FR-057). |
| `max_api_token_lifetime_days` | smallint, nullable | null, meaning none (FR-049) | Administrators. Allowed values: null, 30, 90, 180, 365. |
| `max_api_token_lifetime_set_at` | datetime, nullable | Set when the maximum changes (R12). | Set by the action only. |

Guests are refused regardless of `can_create_api_tokens_group` (FR-058). The
server-level operator switch is a server setting (FR-060), not a realm field.

## Relationships

```text
Realm 1--* ApiToken
UserProfile 1--* ApiToken (user)            ApiToken *--0..1 UserProfile (requester, approver)
ConnectionRequest 0..1--1 ApiToken           ConnectionRequest *--0..1 ApiToken (parent_token)
ApiToken 1--* ApiTokenScope, ApiTokenChannel, ApiTokenActivityEvent
ConnectionRequest 1--* ApiTokenActivityEvent
```

## Migration plan

The migrations follow `docs/subsystems/schema-migrations.md`, which requires them
to run safely while the previous release's code is still serving requests.

1. **Expand**: create the new tables and the new realm columns (all nullable or
   defaulted). The previous release ignores them. No existing table is altered
   in a locking way.
2. **Backfill**: none. Existing API keys are not changed (spec Assumptions,
   "Existing data").
3. **Contract**: none in this feature.

Index creation on the new tables happens inside the table-creating migration,
because the tables are empty when created. No `CONCURRENTLY` index on a
populated table is needed.
