# Data Model: API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/api_tokens.py` and are exported from
`zerver/models/__init__.py`. All are scoped to one realm. Field names are the
proposed column names; exact Django field options are settled during
implementation.

## ApiToken

A credential belonging to one user or bot.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | Public identifier in the API. |
| `realm` | FK Realm, CASCADE | Always equals `user_profile.realm`. |
| `user_profile` | FK UserProfile, CASCADE | The token's user. Requests act as this user. |
| `kind` | small int | `PERSONAL = 1`, `BOT = 2`, `CONNECTION = 3`. |
| `name` | varchar(60) | Literal text; validated per research R13. |
| `scopes` | array of varchar | Non-empty subset of the scope catalog. |
| `channel_limited` | bool | False: no channel list. True: only channels in `ApiTokenChannel`, possibly none. |
| `secret_hash` | char(64), unique, null | SHA-256 hex. Null while a connection is approved but unclaimed, and after revocation. |
| `secret_last_four` | char(4) | Display only. Empty until a secret exists. |
| `previous_secret_hash` | char(64), unique, null | Accepted until `previous_secret_valid_until`. |
| `previous_secret_valid_until` | timestamptz, null | |
| `pending_secret_hash` | char(64), unique, null | Candidate sent to the hook, not yet confirmed (research R3). |
| `expires_at` | timestamptz | Always set (spec: every token has an expiry). |
| `created_at` | timestamptz | |
| `created_by` | FK UserProfile, SET_NULL, null | The person who created it (owner for bot tokens, approver for connections). |
| `last_used_at` | timestamptz, null | Updated at most once a minute. |
| `rotation_interval_days` | small int, null | 1–90; null means automatic rotation is off. |
| `next_rotation_at` | timestamptz, null | Set when the interval is set and after each rotation. |
| `rotation_hook_url` | varchar, null | `https` only. |
| `rotation_hook_signing_secret` | varchar, null | Needed to sign deliveries, so stored; returned once when set or claimed, never listed afterwards. |
| `requester` | FK UserProfile, SET_NULL, null | Connections only: who opened the connect link. |
| `approver` | FK UserProfile, SET_NULL, null | Connections only: who approved. Equals `user_profile`. |
| `app_name` | varchar(60), null | Connections only: name supplied by the app at request time, kept even if the connection is renamed. |
| `expiry_reminders_sent` | small int | Bit flags for the 7-day and 1-day reminders; cleared when expiry is moved later. |
| `revoked_at` | timestamptz, null | Set on revocation; the row is then hidden from live lists. |
| `revoked_by` | FK UserProfile, SET_NULL, null | Null for automatic reasons. |
| `revocation_reason` | small int, null | `BY_PERSON`, `USER_DEACTIVATED`, `REQUESTER_DEACTIVATED`, `PASSWORD_CHANGED`, `EXPIRED`, `UNCLAIMED`. |

**Indexes and constraints**

- Unique on each of the three hash columns (nullable).
- Index `(user_profile, revoked_at)` for per-user lists and limits.
- Index `(realm, revoked_at)` for the administrator list.
- Partial index on `next_rotation_at` where not revoked, and on `expires_at`
  where not revoked, for the scheduler.
- Check: `scopes` non-empty; `rotation_interval_days` between 1 and 90 when
  set; `kind = CONNECTION` when `requester` is set.

**Derived values**

- *Elevated connection*: `kind = CONNECTION` and `requester != user_profile`.
- *Active*: `revoked_at` is null and `expires_at` is in the future. Unclaimed
  connections count as active for limits.
- *Manager* of a token: `user_profile` for personal and connection tokens;
  the bot's current owner (`user_profile.bot_owner`) for bot tokens,
  evaluated at request time.

**Validation rules (from requirements)**

- Creator is a non-guest member of `can_create_api_tokens_group`; for bot
  tokens, also the bot's owner (FR-001).
- At most 50 active tokens per human user and 10 per bot, counted on
  `user_profile` (FR-003).
- `expires_at` in the future and not beyond `now + max_api_token_lifetime_days`
  when the realm sets one (FR-002, FR-046).
- Every listed channel must be accessible to the token's user when added
  (FR-020). Scopes can never be added by an edit (FR-043).
- A connection that is elevated and holds any `messages:*` scope must be
  channel-limited (FR-031).
- `rotation_hook_url` must be `https` (FR-053).

**State transitions**

```text
                 (personal/bot: created with secret)
                               │
 (connection approved) ──► UNCLAIMED ──claim──► ACTIVE ◄──┐
                               │                  │  │     │ rotate (new secret;
                     24h unclaimed                │  └─────┘ previous valid ≤24h)
                               │                  │
                               ▼                  ▼
                            REVOKED ◄──── revoke / disconnect / user or requester
                               │          deactivated / password changed / expired
                     30 days   ▼
                            (deleted with its activity; audit rows remain)
```

Revocation clears all three hash columns and the signing secret, flushes the
cache entries, cancels pending deliveries and notifies Tornado. Reactivating a
user does not reverse it.

## ApiTokenChannel

One row per channel on a channel-limited token.

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK ApiToken, CASCADE | |
| `stream` | FK Stream, CASCADE | Deleting the channel removes the row; the token stays channel-limited. |

Unique `(api_token, stream)`. An archived channel stays listed but reaches
nothing, because the effective limit is always the listed channels the
token's user can currently access.

## AppConnectionRequest

An app's proposal for access to one organization.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | Internal. |
| `public_id` | char(32), unique | Random; the identifier in the connect link and app-facing API. |
| `realm` | FK Realm, CASCADE | |
| `poll_secret_hash` | char(64) | SHA-256 of the poll secret; compared in constant time. |
| `app_name` | varchar(60) | |
| `scopes` | array of varchar | |
| `channel_limited` | bool | Whether the app named channels. |
| `channel_ids` | array of bigint | Ids as requested; resolved and access-checked at review time. |
| `requested_expires_at` | timestamptz, null | Null means the 90-day default, capped by the realm maximum. |
| `rotation_hook_url` | varchar, null | |
| `version` | int | Starts at 1; incremented on every update by the app. |
| `status` | small int | See below. |
| `requester` | FK UserProfile, SET_NULL, null | Bound on first Connect or Ask. |
| `requester_confirmed_version` | int, null | Version the requester last confirmed. |
| `approver` | FK UserProfile, SET_NULL, null | |
| `upgrade_of` | FK ApiToken, CASCADE, null | Existing connection this would widen. |
| `issued_token` | FK ApiToken, SET_NULL, null | Set on approval. |
| `created_at`, `sent_for_approval_at`, `decided_at`, `claimed_at` | timestamptz | |
| `created_from_ip` | inet | For abuse investigation; not shown to users. |

**Status values and transitions**

```text
 PENDING ──Connect (requester has all access)──────────────► APPROVED ──poll──► CLAIMED
    │                                                            ▲   │
    ├─Ask an administrator──► AWAITING_APPROVAL ──approve────────┘   └─24h──► EXPIRED
    │                              │  │                                       (token revoked,
    │                              │  └─decline / 7 days──► DECLINED / EXPIRED  reason UNCLAIMED)
    │                              │
    │                              └─app update──► PENDING (version+1, confirmations cleared)
    ├─app update──► PENDING (version+1)
    ├─requester declines──► DECLINED
    └─24h untouched──► EXPIRED
```

**Rules**

- App updates are accepted only in `PENDING` and `AWAITING_APPROVAL`
  (FR-033). Any change to scopes, channels, expiry or hook increments
  `version`, clears `requester_confirmed_version` and returns the request to
  `PENDING`; a name-only change also increments `version`, because the name
  is part of what was reviewed.
- Connect, Ask, Approve and Decline carry the `version` the person was
  shown. A mismatch issues nothing and returns the current version (FR-034).
- Approve requires `status = AWAITING_APPROVAL` and
  `requester_confirmed_version = version`.
- Once `requester` is set, only that person and approvers may view or act
  (FR-025).
- For upgrade requests only `upgrade_of.user_profile` may approve, and
  approval adds the scopes and channels to the existing token without
  changing its secret (FR-039).
- "Within a person's own access" is one function,
  `ungrantable_items(user, scopes, channels)`, used by the screen, by
  Connect and by Approve: `users:manage` and `organization:manage` need an
  administrator; message and upload scopes need content access to each
  listed channel; `channels:*` need metadata access to each listed channel.

## ApiTokenRotationDelivery

One row per rotation that has a hook, tracking attempts.

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK ApiToken, CASCADE | |
| `trigger` | small int | `AUTOMATIC`, `MANUAL`. |
| `attempts` | small int | 0–6. |
| `next_attempt_at` | timestamptz, null | Null when finished. |
| `status` | small int | `PENDING`, `DELIVERED`, `FAILED`, `CANCELLED`. |
| `last_outcome` | varchar | Short code: status code, `destination_not_allowed`, `timeout`, `connection_error`. Never the payload or response body. |
| `created_at`, `finished_at` | timestamptz | |

No secret is stored here. For a manual rotation the secret was already shown
to the person; the delivery carries a candidate created at attempt time only
for automatic rotations. A manual rotation with a hook delivers the same
secret the person sees within the request that created it (one synchronous
attempt); if that fails the person still has the secret and the failure is
recorded.

## ApiTokenActivity

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK ApiToken, CASCADE | Deleted with the token 30 days after revocation. |
| `realm` | FK Realm, CASCADE | |
| `event_type` | small int | `CREATED`, `REQUESTED`, `APPROVED`, `CLAIMED`, `ACCESS_CHANGED`, `RENAMED`, `ROTATED`, `DELIVERY_SUCCEEDED`, `DELIVERY_FAILED`, `REVOKED`, `USED`. |
| `acting_user` | FK UserProfile, SET_NULL, null | Null for automatic events and usage. |
| `event_time` | timestamptz | |
| `capability` | varchar, null | `USED` only: the endpoint's name. |
| `ip_address` | inet, null | `USED` only. |
| `extra_data` | JSON | Old/new values, delivery outcome code. Never a secret or hash. |

Index `(api_token, event_time)`. `USED` rows: at most one per token,
capability and hour, deleted after 90 days.

## Changes to existing models

**Realm** (`zerver/models/realms.py`)

- `can_create_api_tokens_group`: FK to a user group, default
  `role:members`, registered in `REALM_PERMISSION_GROUP_SETTINGS`.
- `can_approve_app_connections_group`: FK to a user group, default
  `role:administrators`, registered likewise, owner-only to change.
- `max_api_token_lifetime_days`: nullable positive small int, one of
  30, 90, 180, 365.

Each group setting follows the existing three-migration pattern (add
nullable, backfill default, make non-null).

**RealmAuditLog** (`zerver/models/realm_audit_logs.py`)

- No schema change. New `AuditLogEventType` values: `API_TOKEN_CREATED`,
  `API_TOKEN_APPROVED`, `API_TOKEN_ACCESS_CHANGED`, `API_TOKEN_ROTATED`,
  `API_TOKEN_REVOKED`, plus `REALM_PROPERTY_CHANGED` for the three settings
  through the existing mechanism.
- `extra_data["api_token_id"]` on any row written during a request made with
  a token (research R9).

**UserProfile**: no change. The Full access key (`api_key`) is untouched.

## Non-persistent types

- `ApiTokenContext` (frozen dataclass on `RequestNotes`): `token_id`,
  `scopes`, `channel_limit`.
- `ChannelLimit` (frozen dataclass): `channel_ids: frozenset[int]`, with
  `permits_channel(stream_id)`, `permits_message(message)` and
  `recipient_ids()` helpers.
- `ClientDescriptor` additions in Tornado: `api_token_id`,
  `api_token_scopes`, `api_token_channel_ids`, `api_token_expires_at`.

## Migrations

All additive; no data migration of existing rows beyond backfilling the two
group settings. New tables are created empty. Reverse migrations drop the
new tables and columns.
