# Data Model: API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All new models live in a new module `zerver/models/api_tokens.py`, re-exported
from `zerver/models/__init__.py`, with one hand-reviewed migration
(`zerver/migrations/0819_api_tokens.py`, number to be adjusted at merge
time) for the new tables and a second one for the new `Realm` fields. See
`docs/subsystems/schema-migrations.md`. Rationale for each design choice is
in [research.md](./research.md).

---

## 1. `TokenScope` (enum, not a table)

`zerver/lib/api_tokens.py` — `class TokenScope(StrEnum)`:

| Value | Meaning (summary — full mapping in [contracts/scope-catalog.md](./contracts/scope-catalog.md)) |
|---|---|
| `messages:read` | Read messages, search, history, read receipts, own read/star flags, message events |
| `messages:send` | Send messages, edit own content, reactions, typing, uploads, drafts, scheduled messages |
| `messages:manage` | Move/resolve topics, delete messages, moderate others' messages (as permitted) |
| `channels:read` | Channel list, subscriptions, topics, channel metadata |
| `channels:manage` | Subscribe/unsubscribe, create/update/archive channels, folders |
| `users:read` | Users, user groups, presence (incl. own heartbeat), custom profile fields |
| `users:manage` | Invite, deactivate/reactivate, roles, user groups, others' profile fields |
| `organization:manage` | Organization settings, emoji, linkifiers, playgrounds, default channels, domains |
| `uploads:read` | Download uploaded files and thumbnails |

Stored on tokens as a list of strings. The Full access key implicitly has
every scope (no storage change). `TokenScope.ANY` is an internal marker used
only in endpoint declarations (`GET /tokens/me`, `POST /register`,
`GET /events`); it is never stored and never offered.

---

## 2. `ApiToken`

A credential belonging to exactly one user.

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | Public `token_id` in the API |
| `realm` | FK `Realm`, CASCADE | Denormalized for admin listing and indexes |
| `user` | FK `UserProfile`, CASCADE | **Token's user**; requests run as this user (FR-003) |
| `kind` | PositiveSmallInteger choices | `PERSONAL=1`, `BOT=2`, `CONNECTION=3` |
| `name` | CharField(60) | 1–60 chars, stripped; for connections the app name (untrusted plain text) |
| `scopes` | ArrayField(CharField(32)) | Non-empty subset of `TokenScope`; validated |
| `allowed_channel_ids` | ArrayField(IntegerField), null | `NULL` = not channel-limited; `[]` = nothing readable/sendable (FR-019) |
| `secret_hash` | CharField(64), unique, null | `sha256` hex of current secret; `NULL` only while an approved connection is unclaimed |
| `secret_last_four` | CharField(4) | For display |
| `previous_secret_hash` | CharField(64), unique, null | Valid only until `previous_secret_valid_until` |
| `previous_secret_valid_until` | DateTimeField, null | |
| `date_created` | DateTimeField | |
| `expires_at` | DateTimeField | Never null for new tokens (no "no expiry", FR-011) |
| `last_used_at` | DateTimeField, null | Updated asynchronously (research R11) |
| `revoked_at` | DateTimeField, null | Non-null ⇒ refused |
| `revoked_by` | FK `UserProfile`, SET_NULL, null | Acting user for revocation |
| `rotation_interval_days` | PositiveSmallInteger, null | 1–90; requires `rotation_hook_url` |
| `rotation_hook_url` | URLField(2000), null | `https` only |
| `rotation_signing_secret` | CharField(64), null | HMAC key; generated when rotation/hook is enabled; shown once |
| `next_rotation_at` | DateTimeField, null, db_index | Set when rotation enabled; also used for retry scheduling |
| `rotation_failed_attempts` | PositiveSmallInteger, default 0 | 0–5; reset on success |
| `requested_by` | FK `UserProfile`, SET_NULL, null | Connections only |
| `approved_by` | FK `UserProfile`, SET_NULL, null | Connections approved by an approver (≠ requester) |
| `expiry_reminder_7d_sent_at` | DateTimeField, null | Idempotency for FR-050 |
| `expiry_reminder_1d_sent_at` | DateTimeField, null | |

**Indexes / constraints**
- Unique: `secret_hash`, `previous_secret_hash` (partial unique on non-null).
- Index `(realm, revoked_at)` for admin lists; `(user, revoked_at)` for
  per-user lists and the active-token count; partial index on
  `next_rotation_at` where `revoked_at IS NULL`.
- Check constraint: `rotation_interval_days IS NULL OR rotation_hook_url IS NOT NULL`.
- Check constraint: `rotation_interval_days BETWEEN 1 AND 90`.

**Derived properties**
- `is_active(now)`: `revoked_at is None and secret_hash is not None and expires_at > now`.
- `secret_matches_previous(now)`: `previous_secret_valid_until > now`.
- `owner_kind_for_viewer(viewer)`: token's user / requester-only / admin.

**Validation rules**
- Creation (FR-001, FR-002, FR-011, FR-018, FR-043):
  - Creator is not a guest and is in `can_create_api_tokens_group`
    (personal) or owns the bot (bot tokens; bot-owner rules as
    `regenerate_bot_api_key`).
  - Active-token count for `user`: < 50 (human) or < 10 (bot); checked under
    `select_for_update` on the user row to avoid races.
  - `expires_at` ∈ {now+7d, +30d, +90d, +365d} or a future date;
    `expires_at ≤ now + min(365d, realm.api_token_max_lifetime_days)`.
  - Every id in `allowed_channel_ids` is a channel the token's user can
    currently access (`access_stream_by_id` semantics for reading).
  - `rotation_hook_url` scheme is `https`.
- Every request (FR-004): `scope ∈ scopes` AND (channel ⊂ allowed list when
  limited) AND the user's normal permission checks.

**State transitions**

```text
                    approve (connection)
   [unclaimed] ──────────────claim─────────────▶ [active]
       │  (secret_hash NULL)                       │  ▲
       │ 1h unclaimed                               │  │ rotate (current→previous,
       ▼                                            │  │  new current; overlap 24h)
   [revoked] ◀──── revoke / disconnect / ───────────┘──┘
       ▲            user deactivated / password change
       │
   [expired] (expires_at ≤ now; computed, not stored)
created directly (personal/bot) ─────────────────▶ [active]
```

Revoked rows are kept (hidden from lists after 0 days for connections,
30 days for other kinds) — never hard-deleted except by user/realm
deletion cascade.

---

## 3. `ApiTokenConnectionRequest`

A proposal from an app to an organization.

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | Internal |
| `public_id` | CharField(32), unique | Unguessable `request_id` in URLs and API |
| `realm` | FK `Realm`, CASCADE | From the subdomain the request was sent to |
| `app_name` | CharField(60) | Untrusted plain text |
| `scopes` | ArrayField(CharField(32)) | |
| `allowed_channel_ids` | ArrayField(IntegerField), null | |
| `requested_expiry_days` | PositiveSmallInteger, null | Clamped to realm maximum at approval |
| `rotation_hook_url` | URLField(2000), null | Takes effect only once approved (FR-038) |
| `poll_secret_hash` | CharField(64) | sha256 of `zp_…` poll secret |
| `version` | PositiveInteger, default 1 | Advanced on every app modification (FR-023) |
| `status` | PositiveSmallInteger choices | `PENDING`, `NEEDS_APPROVAL`, `APPROVED`, `DECLINED`, `CLAIMED`, `EXPIRED` |
| `requester` | FK `UserProfile`, SET_NULL, null | First signed-in user to open the connect link |
| `approver` | FK `UserProfile`, SET_NULL, null | Who approved (self for **Connect**) |
| `decided_by` | FK `UserProfile`, SET_NULL, null | Who declined/approved |
| `upgrade_of` | FK `ApiToken`, SET_NULL, null | Existing connection being upgraded (FR-031) |
| `issued_token` | FK `ApiToken`, SET_NULL, null | |
| `approvers_notified_at` | DateTimeField, null | Ensures one DM per request (Edge Case) |
| `date_created` | DateTimeField | |
| `date_updated` | DateTimeField | |
| `date_approved` | DateTimeField, null | For the 1-hour claim window |
| `source_ip` | GenericIPAddressField, null | For Activity and abuse investigation |

**Indexes**: `public_id` unique; `(realm, status)` for the Requests tab and
the per-realm open-request cap.

**Validation rules**
- `app_name`: 1–60 characters after stripping; control characters
  removed; never rendered as markup.
- Scopes: non-empty subset of `TokenScope`. Channels: ids that exist in the
  realm (access is checked against the requester/approver later; unknown
  ids are refused to avoid probing differences — every invalid id gives the
  same error).
- Open requests per realm < 100 at creation.

**State transitions** (all transitions under `select_for_update`)

```text
 create ─▶ PENDING ──connect (self-approval, version matches)──▶ APPROVED ──claim──▶ CLAIMED
             │  ▲                                                  │
             │  │ app modifies (version+1)                         │ 1h unclaimed
   ask admin │  │                                                  ▼
             ▼  │                                               EXPIRED (token revoked)
        NEEDS_APPROVAL ──approve (approver holds all access, version matches)──▶ APPROVED
             │
   decline (requester or approver) ─▶ DECLINED
 PENDING / NEEDS_APPROVAL older than 24h ─▶ EXPIRED
```

- Modification allowed only in `PENDING`/`NEEDS_APPROVAL`; from
  `NEEDS_APPROVAL` it returns to `PENDING` (FR-023).
- Upgrade requests (`upgrade_of` set) on approval update the existing
  token's scopes/channels (secret unchanged), record `scopes_changed`, and
  move directly to `CLAIMED` — the app already holds the secret.

---

## 4. `ApiTokenEvent`

Lifecycle and sampled-use record (FR-046, FR-047).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `realm` | FK `Realm`, CASCADE | |
| `token` | FK `ApiToken`, SET_NULL, null | Survives token deletion |
| `token_name` | CharField(60) | Captured at event time |
| `token_user` | FK `UserProfile`, SET_NULL, null | Captured |
| `event_type` | PositiveSmallInteger choices | `CREATED`, `REQUESTED`, `APPROVED`, `DECLINED`, `CLAIMED`, `SCOPES_CHANGED`, `RENAMED`, `EXPIRY_SHORTENED`, `ROTATED`, `HOOK_CHANGED`, `HOOK_DELIVERED`, `HOOK_FAILED`, `REVOKED`, `USED` |
| `acting_user` | FK `UserProfile`, SET_NULL, null | `NULL` for system actions (automatic rotation, expiry jobs) |
| `event_time` | DateTimeField, db_index | |
| `ip_address` | GenericIPAddressField, null | `USED` and user-initiated events |
| `endpoint` | CharField(200), null | `USED` only, e.g. `GET get_messages_backend` |
| `extra_data` | JSONField, default dict | e.g. old/new scopes, HTTP status for hook events (never secrets, never response bodies) |

**Indexes**: `(token, event_time)`, `(realm, event_time)`,
`(event_type, event_time)` for the 90-day `USED` purge.

**Retention**: `USED` rows deleted after 90 days by the periodic job; all
other rows kept for the lifetime of the realm (same as `RealmAuditLog`).

---

## 5. `RealmAuditLog` additions

New `AuditLogEventType` values in `zerver/models/realm_audit_logs.py`
(numbering in the user range near `USER_API_KEY_CHANGED = 127`, picking
unused values): `API_TOKEN_CREATED`, `API_TOKEN_CONNECTION_APPROVED`,
`API_TOKEN_ACCESS_INCREASED`, `API_TOKEN_ROTATION_HOOK_CHANGED`,
`API_TOKEN_REVOKED`. `modified_user` = token's user; `acting_user` =
actor; `extra_data` = token id, name, scopes, channel ids, `requested_by`,
`approved_by` (FR-048). Routine rotations and `USED` are **not** written.

---

## 6. `Realm` additions (organization token settings)

| Field | Type | Default | Who can change |
|---|---|---|---|
| `can_create_api_tokens_group` | FK `NamedUserGroup` (group setting) | `role:members` | Administrators |
| `can_approve_app_connections_group` | FK `NamedUserGroup` (group setting) | `role:administrators` | Owners |
| `api_token_max_lifetime_days` | PositiveSmallInteger, null | `NULL` (= 365-day cap, FR-011) | Administrators; choices `NULL`, 30, 90, 180, 365 |

Both group settings registered in `Realm.REALM_PERMISSION_GROUP_SETTINGS`
with `allow_everyone_group=False`; guests are additionally excluded in code.
Changes generate `realm`/`update_dict` events and `REALM_PROPERTY_CHANGED`
audit rows through existing code paths.

## 7. Server setting

`API_TOKENS_ENABLED: bool = True` in `zproject/default_settings.py`.

## 8. Tornado `ClientDescriptor` additions (in-memory, serialized)

| Field | Type | Notes |
|---|---|---|
| `api_token_id` | `int \| None` | Set when the queue was registered with a token |
| `api_token_scopes` | `list[str] \| None` | Filters event types |
| `api_token_allowed_channel_ids` | `list[int] \| None` | Filters content events (research R7) |

Updated in place by an internal `api_token_update` notice; queues are
deleted on revocation.

## Relationships summary

```text
Realm 1─* ApiToken *─1 UserProfile (token's user)
                   *─0..1 UserProfile (requested_by / approved_by / revoked_by)
Realm 1─* ApiTokenConnectionRequest ─0..1 ApiToken (issued_token / upgrade_of)
Realm 1─* ApiTokenEvent *─0..1 ApiToken (SET_NULL)
```
