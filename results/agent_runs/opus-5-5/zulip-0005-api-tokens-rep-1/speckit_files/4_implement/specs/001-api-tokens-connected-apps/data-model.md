# Data Model: API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All new models live in a new module, `zerver/models/api_tokens.py`. It is
re-exported from `zerver/models/__init__.py`, as the other `zerver/models/*`
modules are. Migrations follow `docs/subsystems/schema-migrations.md`. The latest
existing migration is `0818`, so the new ones are numbered `0819`+, renumbered at
merge time if needed:

- `0819_api_tokens`: the new tables.
- `0820_realm_api_token_settings`: the realm fields, with the group FKs nullable.
- `0821_backfill_realm_api_token_groups`: a data migration that sets the group
  FKs from each realm's system groups.
- `0822_realm_api_token_groups_not_null`.

No existing data is changed. `UserProfile.api_key` (the "Full access key") is
untouched (FR-010).

---

## ApiToken

A credential belonging to exactly one user (human or bot) in one realm (FR-003).

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | Public token ID used in the API |
| `realm` | FK `Realm`, CASCADE | Must equal `user.realm`; used for the same-realm check (FR-005) and for admin listings |
| `user` | FK `UserProfile`, CASCADE | The **token's user**. Requests act as this user (FR-003) |
| `kind` | PositiveSmallIntegerField, choices | `PERSONAL=1`, `BOT=2`, `CONNECTION=3` |
| `name` | CharField(max_length=60) | FR-001; for connections it starts as the app name |
| `scopes` | ArrayField(CharField(max_length=30)) | Values from `ApiTokenScope` (9 beta scopes, FR-011); non-empty, deduplicated, stored sorted |
| `is_channel_limited` | BooleanField(default=False) | **Separate from the channel list**. If every listed channel is deleted, the token must not become unrestricted |
| `channels` | M2M `Stream` through `ApiTokenChannel` | Meaningful only when `is_channel_limited` |
| `expires_at` | DateTimeField | Required. Capped by `Realm.max_api_token_lifetime_days` at write time (FR-009) |
| `date_created` | DateTimeField(default=now) | |
| `created_by` | FK `UserProfile`, null, SET_NULL | Who created it. For bots this is the bot owner; for connections it is the approving user |
| `requested_by` | FK `UserProfile`, null, SET_NULL | Connections only: the member who opened the connect link (FR-024, FR-027) |
| `approved_by` | FK `UserProfile`, null, SET_NULL | Connections approved by someone other than the requester ("approved by <approver>") |
| `app_name` | CharField(max_length=60), null | Connections: self-declared app name (FR-028) |
| `last_used_at` | DateTimeField, null | Updated at most once a minute (FR-047) |
| `secret_last_four` | CharField(max_length=4), blank | The last 4 characters of the current secret (FR-006). Empty until a connection is claimed |
| `rotation_interval_days` | PositiveSmallIntegerField, null | 1–90 (FR-030); null means automatic rotation is off |
| `next_rotation_at` | DateTimeField, null, indexed (partial: not null and not revoked) | |
| `rotation_hook_url` | URLField(max_length=2048), null | Must be `https` (FR-030) |
| `rotation_signing_secret` | CharField(max_length=64), null | HMAC key, shown once (FR-032). Stored so the server can sign; never returned again |
| `expiry_reminder_sent_days` | PositiveSmallIntegerField, null | 7 or 1: the last reminder sent (FR-045). Reset when the expiry is edited |
| `revoked_at` | DateTimeField, null | Soft delete (FR-040). Non-null means it is hidden from lists and rejected at auth |
| `revoked_by` | FK `UserProfile`, null, SET_NULL | |
| `revocation_reason` | PositiveSmallIntegerField, null | `USER=1`, `ADMIN=2`, `REQUESTER_DISCONNECT=3`, `USER_DEACTIVATED=4`, `PASSWORD_CHANGED=5`, `EXPIRED_PURGE=6` |

**Indexes and constraints**
- `Index(fields=["realm", "user"], condition=Q(revoked_at__isnull=True))`: for
  listings and the active-count limit.
- `Index(fields=["requested_by"], condition=Q(requested_by__isnull=False))`: for
  the requester's **Connected apps**.
- `CheckConstraint(rotation_interval_days IS NULL OR rotation_interval_days BETWEEN 1 AND 90)`.

**Validation rules**, in `zerver/lib/api_tokens.py`:
- `1 ≤ len(name.strip()) ≤ 60`.
- Scopes are a non-empty subset of `ApiTokenScope`.
- Active-token limit (FR-002): at most 50 tokens with `revoked_at IS NULL` and
  `expires_at > now` for a human user, and at most 10 for a bot. This is checked
  under `select_for_update` on the `UserProfile` row, so concurrent creates can't
  exceed it.
- Expiry presets are 7, 30, 90 or 365 days, or an explicit date in the future.
  The expiry must be `≤ now + realm.max_api_token_lifetime_days`.
- Every listed channel must be accessible to the token's user at write time
  (`access_stream_by_id`) (FR-017). Channel lists are only allowed if the token
  has `messages:read` or `messages:send`. Otherwise the limit is meaningless; it
  is accepted and ignored for other scopes.
- `rotation_hook_url` must use the `https` scheme and pass `check_url`.
- Guests can never be the token's user for `PERSONAL` or `CONNECTION` tokens
  (FR-029).
- `BOT` tokens: `user.is_bot` must hold, and the creator must pass
  `access_bot_by_id`, i.e. be the bot's owner or an admin (US7).

**Derived**
- *Active*: `revoked_at IS NULL AND expires_at > now() AND user.is_active AND realm active AND settings.API_TOKENS_ENABLED`.
- *Actions on connection tokens* (FR-027):
  - The token's user and admins can rename, edit, rotate, set the hook and revoke.
  - A requester who is not the token's user can view and disconnect only.
  - Implemented in `access_api_token(user, token_id, *, for_modification)`.

## ApiTokenSecret

A secret verifier. A token has at most two valid ones at any time (FR-031).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `token` | FK `ApiToken`, CASCADE | |
| `secret_hash` | CharField(max_length=64), **unique** | `sha256(secret).hexdigest()`; the only lookup key on the auth hot path |
| `valid_until` | DateTimeField, null | Null means the current secret. Otherwise it is the end of the previous secret's grace window (rotation time + 24 h) |
| `date_created` | DateTimeField | |

**Rules**
- Exactly one row with `valid_until IS NULL` per token once it has been issued:
  `UniqueConstraint(fields=["token"], condition=Q(valid_until__isnull=True))`.
- On rotation:
  1. Delete any existing rows with a non-null `valid_until` for the token.
  2. Set the current row's `valid_until` to now + 24 h.
  3. Insert a new current row.

  At most two rows remain.
- On a delivery retry (research R9), only the current row's hash is replaced.
- Rows past `valid_until` are ignored at auth and deleted by `process_api_tokens`.

## ApiTokenChannel (M2M through)

| Field | Type | Notes |
|---|---|---|
| `token` | FK `ApiToken`, CASCADE | |
| `stream` | FK `Stream`, CASCADE | When a channel is deleted the row goes, but `is_channel_limited` keeps the token restricted (to fewer channels, possibly none) |

`UniqueConstraint(fields=["token", "stream"])`.

## ApiConnectionRequest

A proposal from an app to obtain a token (FR-019 – FR-026).

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | Internal |
| `request_id` | CharField(max_length=32), unique | Public, random base62; used in the connect link |
| `realm` | FK `Realm`, CASCADE | From the subdomain at creation |
| `app_name` | CharField(max_length=60) | Self-declared |
| `scopes` | ArrayField(CharField) | |
| `is_channel_limited` | BooleanField | |
| `channels` | M2M `Stream` through `ApiConnectionRequestChannel` | IDs matching no channel in the realm are dropped (research R16) |
| `requested_expiry_days` | PositiveSmallIntegerField, null | From the app. Null means the realm maximum, or 90 days if no maximum is set **(design review)** |
| `approved_expires_at` | DateTimeField, null | An earlier expiry chosen by the approver (FR-023) |
| `rotation_hook_url` | URLField, null | Shown before approval (FR-036) |
| `poll_secret_hash` | CharField(max_length=64) | SHA-256 of `zp_…` |
| `version` | PositiveIntegerField(default=1) | Incremented on every app update (FR-020) |
| `status` | PositiveSmallIntegerField | See the state machine below |
| `requested_by` | FK `UserProfile`, null, SET_NULL | The member who opened the link and clicked Connect or Ask |
| `decided_by` | FK `UserProfile`, null, SET_NULL | The approver or decliner |
| `date_decided` | DateTimeField, null | When the request was approved or declined; approved requests unclaimed 24 h later expire (research R16) |
| `extends_token` | FK `ApiToken`, null, CASCADE | Set when the request was created with an existing connection token (FR-026) |
| `issued_token` | FK `ApiToken`, null, SET_NULL | Set on approval |
| `created_ip` | GenericIPAddressField, null | |
| `date_created`, `date_updated` | DateTimeField | |
| `expires_at` | DateTimeField | `date_created + 24h` (FR-021) |

**Indexes**
- `(realm, status)`, partial on `status IN (PENDING, NEEDS_APPROVAL)`: for the
  approver Requests tab and the expiry sweep.

**Validation**
- `app_name` is 1–60 characters.
- Scopes are valid and non-empty.
- Channel IDs must exist in the realm. Access is evaluated per user on the connect
  page, not at creation, because the app is unauthenticated. Unknown IDs are
  refused without revealing private channel names: they render as
  "Unknown or private channel (ID n)" and always count as **Needs approval**.
- Hook URLs must be `https`.

### State machine

```text
                  app PATCH (version++)
                 ┌──────────────┐
                 ▼              │
  create ──► PENDING ───────────┘
               │  │  member clicks Connect (all grantable, version matches)
               │  └──────────────────────────────────────────────► APPROVED
               │ member clicks "Ask an administrator" (version matches)
               ▼
         NEEDS_APPROVAL ── app PATCH (version++) ──► PENDING
               │  │ approver Approve (version matches, approver can grant)
               │  └────────────────────────────────────────────► APPROVED
               │ approver Decline
               ▼
            DECLINED (terminal)

  APPROVED ── app claim ──► CLAIMED (terminal; secret returned exactly once)
  PENDING / NEEDS_APPROVAL ── 24h elapsed ──► EXPIRED (terminal)
```

- `PENDING=1`, `NEEDS_APPROVAL=2`, `APPROVED=3`, `DECLINED=4`, `CLAIMED=5`,
  `EXPIRED=6`.
- Every transition runs in `transaction.atomic()` with
  `select_for_update()`. It checks both the expected source state and, for
  decisions, the expected `version`. A mismatch raises
  `ConnectionRequestChangedError` or `ConnectionRequestAlreadyDecidedError`.
- On `APPROVED`:
  - For a new connection, an `ApiToken(kind=CONNECTION)` is created with **no**
    secret rows. The token's user is the requester when they could grant
    everything; otherwise it is the approver.
  - For an extension, `extends_token`'s scopes and channels become the union of
    the old and requested values, and `issued_token = extends_token`.
- On `CLAIMED`:
  - For a new connection, the secret is generated and its hash stored, and
    `secret_last_four` is set.
  - For an extension, nothing new is generated (FR-026).
- `APPROVED` requests that aren't claimed within 24 h of approval move to
  `EXPIRED`, and their unusable token is revoked **(design review)**.

## ApiTokenEvent

Activity entries (FR-042). They are not the audit log (see `RealmAuditLog` below).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `token` | FK `ApiToken`, CASCADE | Purged 90 days after the token's `revoked_at` (FR-040) |
| `realm` | FK `Realm`, CASCADE | Denormalized for admin queries |
| `event_type` | PositiveSmallIntegerField | `CREATED=1`, `REQUESTED=2`, `APPROVED=3`, `DECLINED=4`, `CLAIMED=5`, `RENAMED=6`, `SCOPES_CHANGED=7`, `CHANNELS_CHANGED=8`, `EXPIRY_CHANGED=9`, `ROTATION_SETTINGS_CHANGED=10`, `ROTATED=11`, `HOOK_DELIVERED=12`, `HOOK_FAILED=13`, `REVOKED=14`, `USED=15` |
| `acting_user` | FK `UserProfile`, null, SET_NULL | Null for system actions (automatic rotation) and app actions |
| `ip_address` | GenericIPAddressField, null | |
| `endpoint` | CharField(max_length=200), null | `"GET /api/v1/messages"`; `USED` only |
| `extra_data` | JSONField(default=dict) | Old and new values, HTTP status for hook events. **Never a secret** (FR-006) |
| `event_time` | DateTimeField, indexed | |

**Index**: `(token, event_time)`.

**Sampling**: at most one `USED` row per `(token, endpoint, hour)`, using a
`cache.add` guard (research R10).

**Retention**: `USED` rows older than 90 days are deleted.

## ApiTokenRotationDelivery

Tracks hook delivery attempts for one rotation (FR-032, FR-033). It **contains no
secret**; each attempt mints a fresh secret (research R9).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | Also the `event_id` sent in the payload |
| `token` | FK `ApiToken`, CASCADE | |
| `rotated_at` | DateTimeField | |
| `previous_secret_valid_until` | DateTimeField | Included in the payload |
| `attempt_count` | PositiveSmallIntegerField(default=0) | Up to 6 attempts in total: 1 initial and 5 retries |
| `next_attempt_at` | DateTimeField, null, indexed (partial: not null) | Null once the delivery is finished |
| `status` | PositiveSmallIntegerField | `PENDING=1`, `DELIVERED=2`, `FAILED=3`, `SUPERSEDED=4` (a newer rotation happened) |
| `last_status_code` | PositiveSmallIntegerField, null | |
| `last_error` | CharField(max_length=200), null | e.g. "timeout", "refused by proxy", "redirect to another host". Never the response body |

## Realm (new fields)

| Field | Type | Default | Who can change |
|---|---|---|---|
| `can_create_api_tokens_group` | FK `UserGroup`, RESTRICT | `role:members` | Administrators (FR-046) |
| `can_approve_api_connections_group` | FK `UserGroup`, RESTRICT | `role:administrators` | Owners only (FR-046) |
| `max_api_token_lifetime_days` | PositiveIntegerField, null | `None` (no maximum) | Administrators; allowed values 30, 90, 180, 365 (FR-039) |

The two group settings are registered in `Realm.REALM_PERMISSION_GROUP_SETTINGS`
with `allow_everyone_group=False` and `allow_internet_group=False`. Guests are
refused in code whatever the group membership (FR-029).

## RealmAuditLog (new event types, no schema change)

These are new `AuditLogEventType` members in a new block (FR-043):
- `API_TOKEN_CREATED = 1100`
- `API_TOKEN_PERMISSIONS_CHANGED = 1101` (scopes, channels or expiry;
  `extra_data` holds the old and new values)
- `API_TOKEN_REVOKED = 1102`
- `API_CONNECTION_APPROVED = 1103`

`modified_user` is the token's user, `acting_user` is the actor, and `extra_data`
includes `token_id`.

## UserProfile and Stream

There are no schema changes. Relationships used:
- `UserProfile` 1–N `ApiToken`, as the token's user, the requester and the
  approver.
- `Stream` N–M `ApiToken` through `ApiTokenChannel`.
- `UserProfile.api_key` is unchanged and still acts as the Full access key.

## In-memory and request-scoped structures (not persisted)

- **`ApiTokenAuth`**, a frozen dataclass in `zerver/lib/api_tokens.py`, stored on
  `RequestNotes.api_token`. Fields:
  - `token_id: int`
  - `scopes: frozenset[ApiTokenScope]`
  - `allowed_channel_ids: frozenset[int] | None`
  - `allowed_recipient_ids: frozenset[int] | None`
- **The `current_channel_restriction` ContextVar** holds `ChannelRestriction | None`,
  set only for token requests (research R5).
- **`ClientDescriptor`** (Tornado event queue) gains `api_token_id: int | None`
  and `allowed_channel_ids: list[int] | None`. Both are persisted in the queue
  dump and default to `None` when an older dump is loaded (research R7).
