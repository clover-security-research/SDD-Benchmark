# Data Model: API Tokens & Connected Apps

**Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/api_tokens.py` and are exported from
`zerver/models/__init__.py`. All are per-realm and cascade with the
realm. None are included in realm exports (research R16).

## ApiToken

A credential for exactly one user. Rows are never deleted while the
realm exists (research R10).

| Field | Type | Notes |
|---|---|---|
| `id` | auto | Public identifier (`token_id`) |
| `realm` | FK Realm, CASCADE | |
| `user_profile` | FK UserProfile, CASCADE | The token's user (human or bot) |
| `kind` | small int | `PERSONAL = 1`, `BOT = 2`, `CONNECTION = 3` |
| `name` | char(60) | 1–60 characters; for connections, the app name |
| `scopes` | JSON list of str | Non-empty subset of the scope catalog |
| `channel_limited` | bool | False = no channel limit |
| `secret_hash` | char(64), unique, null | SHA-256 hex of the current secret; null when revoked or approved-but-unclaimed |
| `secret_last_four` | char(4) | Display only |
| `secret_generation` | int, default 1 | Incremented on every rotation |
| `previous_secret_hash` | char(64), unique, null | Set by rotation |
| `previous_secret_expires_at` | datetime, null | 24 hours after rotation, or null |
| `expires_at` | datetime | Required (FR-057) |
| `created_at` | datetime | |
| `created_by` | FK UserProfile, SET_NULL, null | Who created or approved it |
| `last_used` | datetime, null | Updated at most every five minutes |
| `rotation_interval_days` | small int, null | 1–90 |
| `next_rotation_at` | datetime, null, indexed | |
| `rotation_hook_url` | URL (max 2048), null | `https` only |
| `rotation_signing_secret` | char(43), null | Returned once; cleared on revocation |
| `requester` | FK UserProfile, SET_NULL, null | Connections only |
| `approver` | FK UserProfile, SET_NULL, null | Connections only; equals `user_profile` when administrator-approved |
| `revoked_at` | datetime, null | |
| `revoked_by` | FK UserProfile, SET_NULL, null | |
| `expiry_reminder_7d_sent`, `expiry_reminder_1d_sent` | bool | Reset when the expiry changes |

**Derived**: `is_admin_approved` = `kind == CONNECTION and requester_id
!= user_profile_id`. `is_active` = not revoked and `expires_at > now`.

**Indexes**: unique on each hash; `(user_profile, revoked_at)`;
`(realm, revoked_at)`; `(requester)`; partial on `next_rotation_at`
where not revoked.

**Validation**

- `scopes` non-empty, each in the catalog.
- `expires_at` in the future at creation and edit, and no later than
  now + `realm.api_token_max_lifetime_days` when that is set (FR-056).
- Active tokens per `user_profile`: at most 50 for a human, 10 for a
  bot, checked while holding a row lock on the user (FR-003).
- `rotation_hook_url` must pass the address rules in
  [contracts/rotation-hook.md](./contracts/rotation-hook.md).
- Administrator-approved connection with any message scope:
  `channel_limited` must be true with at least one channel (FR-036).

**State transitions**

```text
(connection only)            create / claim
 approved, unclaimed ─────────────┐
                                  ▼
                              ┌─ active ──(rotate)──▶ active (generation + 1,
                              │                       previous secret valid ≤ 24 h)
                              │
          expires_at passes ──┼──▶ expired   (refused; still listed until revoked)
                              │
 revoke / disconnect /        └──▶ revoked   (hashes and signing secret cleared;
 user or requester deactivated /             connections leave lists at once,
 password change /                           others after 30 days)
 unclaimed for 24 h
```

Revocation is final. Reactivating a user does not restore tokens.

## ApiTokenChannel

The channel list of a channel-limited token.

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK ApiToken, CASCADE | |
| `stream` | FK Stream, CASCADE | |

Unique on `(api_token, stream)`. A row can be added only if the token's
user has content access to the channel at that moment (FR-023); for an
administrator-approved connection the requester can only remove rows.
A row never grants anything by itself: every use also requires the
token's user to have access now.

## AppConnectionRequest

An app's proposal for access to one organization.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, primary key | Appears in the connect link |
| `realm` | FK Realm, CASCADE | |
| `secret_hash` | char(64) | SHA-256 of the request secret |
| `app_name` | char(60) | Validated; always shown as plain text |
| `requested_scopes` | JSON list of str | |
| `requested_channels` | JSON list of str, null | Channel names as sent by the app; null = no limit requested |
| `requested_expires_at` | datetime, null | Null = approver chooses (default 90 days) |
| `requested_rotation_hook_url` | URL, null | |
| `version` | int, default 1 | Incremented by every app update |
| `status` | small int | `PENDING = 1`, `NEEDS_APPROVAL = 2`, `APPROVED = 3`, `DECLINED = 4`, `CLAIMED = 5`, `EXPIRED = 6` |
| `requester` | FK UserProfile, SET_NULL, null | First member who acted (FR-031) |
| `approver` | FK UserProfile, SET_NULL, null | Who approved or declined |
| `expands_token` | FK ApiToken, CASCADE, null | Set for an expansion (FR-042) |
| `issued_token` | FK ApiToken, SET_NULL, null | Set at approval |
| `created_at`, `asked_at`, `decided_at`, `claimed_at` | datetime | |
| `expires_at` | datetime, indexed | Recomputed on each transition |
| `created_from_ip` | inet | For rate limiting and Activity |

**Indexes**: `(realm, status)`; `(requester, status)`; `expires_at`.

**State transitions**

```text
                    app update (any)         app update adding access
                    ┌──────────┐            ┌──────────────────────────┐
                    ▼          │            ▼                          │
 start ──▶ PENDING ─┴─ Connect (within requester's access) ─▶ APPROVED ─ claim ─▶ CLAIMED
              │                                                 ▲   │
              ├─ Ask an administrator ─▶ NEEDS_APPROVAL ─ approve   └─ 24 h unclaimed ─▶ EXPIRED
              │                              │                          (issued token revoked)
              │                              ├─ decline ─▶ DECLINED
              ├─ decline (requester) ─▶ DECLINED
              │                              └─ 7 days ─▶ EXPIRED
              └─ 24 h with no member acting ─▶ EXPIRED
```

**Rules**

- Updates by the app are accepted only in `PENDING` and
  `NEEDS_APPROVAL` (FR-028).
- Connect, approve and decline carry the `version` the person saw;
  a different current version refuses the action (FR-034).
- An approver can approve only if every scope and channel is within
  the approver's own access now, the approver has room under the token
  limit, and — when the approver is not the requester and a message
  scope is requested — channels are named (FR-035, FR-036).
- For an expansion: the approving person must be the token's user of
  `expands_token`, must still be an approver if they are not the
  requester, and the result must be within their access; approval
  updates the existing token and leaves its secret unchanged (FR-042).
- Claim is one conditional update from `APPROVED` to `CLAIMED`; the
  token secret (and signing secret, if a hook was requested) is created
  in the same transaction and returned only by that call.
- No row reveals channel names to someone who cannot see the channel:
  names are resolved per viewer at read time (FR-039).

## ApiTokenActivity

The Activity view of a token.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm, CASCADE | |
| `api_token` | FK ApiToken, CASCADE | |
| `event_type` | small int | See below |
| `acting_user` | FK UserProfile, SET_NULL, null | Null for system actions |
| `event_time` | datetime | |
| `ip_address` | inet, null | |
| `operation` | char(100), null | View name, for `USED` |
| `extra_data` | JSON | Old/new scopes or channels, hook status code; never a secret |

**Event types**

| Kept indefinitely (lifecycle, FR-062) | Pruned after 90 days (operational) |
|---|---|
| `CREATED`, `REQUESTED`, `APPROVED`, `CLAIMED`, `RENAMED`, `SCOPES_CHANGED`, `CHANNELS_CHANGED`, `EXPIRY_CHANGED`, `ROTATION_SETTINGS_CHANGED`, `ROTATED_MANUALLY`, `REVOKED` | `USED`, `AUTO_ROTATED`, `HOOK_DELIVERED`, `HOOK_FAILED` |

**Indexes**: `(api_token, event_time)`; `(event_type, event_time)` for
pruning. `USED` is written at most once per token, operation and hour.

Lifecycle entries are mirrored into `RealmAuditLog` with new
`AuditLogEventType` values (`API_TOKEN_CREATED`, `API_TOKEN_CHANGED`,
`API_TOKEN_ROTATED`, `API_TOKEN_REVOKED`, `APP_CONNECTION_REQUESTED`,
`APP_CONNECTION_APPROVED`, `APP_CONNECTION_DECLINED`). Automatic
rotations are not mirrored (FR-064).

## RotationHookDelivery

One secret delivery and its retries.

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK ApiToken, CASCADE | |
| `secret_generation` | int | Which rotation this delivers |
| `payload` | JSON, null | Contains the new secret until delivered; cleared on success, on final failure and on revocation |
| `attempts` | small int | 0–6 (one attempt plus five retries) |
| `next_attempt_at` | datetime, null, indexed | Null when finished |
| `status` | small int | `PENDING`, `DELIVERED`, `FAILED` |
| `last_status_code` | small int, null | |
| `last_error` | char(200), null | Category only, e.g. "destination not allowed" |

The pending payload is the only place a token secret exists in
recoverable form, for at most two hours, and only when the owner has
asked for hook delivery. It is never exposed by any endpoint.

## Changes to existing models

### Realm (`zerver/models/realms.py`)

| Field | Type | Default |
|---|---|---|
| `can_create_api_tokens_group` | FK user group, RESTRICT | Members system group; `allow_everyone_group=False` |
| `can_approve_app_connections_group` | FK user group, RESTRICT | Administrators system group; changeable by owners only |
| `api_token_max_lifetime_days` | small int, null | Null; allowed values 30, 90, 180, 365 |

Both group settings are registered in
`Realm.REALM_PERMISSION_GROUP_SETTINGS` and follow the existing
three-migration pattern for group settings (add nullable, backfill,
make non-null).

### RealmAuditLog (`zerver/models/realm_audit_logs.py`)

No schema change. New `AuditLogEventType` values as listed above, and
`extra_data["api_token_id"]` on any row written during a
token-authenticated request (FR-063).

### ClientDescriptor (`zerver/tornado/event_queue.py`, in memory)

Adds `api_token_id`, `api_token_secret_generation`, `token_valid_until`,
`token_channel_ids`, `token_event_types`; all serialized in `to_dict`
and defaulted in `from_dict` for queues saved by older code.

### RequestNotes (`zerver/lib/request.py`, in memory)

Adds `api_token: ApiToken | None`.

## Server settings (`zproject/default_settings.py`)

| Setting | Default | Meaning |
|---|---|---|
| `API_TOKENS_ENABLED` | `True` | Off: all tokens refused, endpoints and screens unavailable (FR-010) |
| `ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS` | `[]` | Exact host names that rotation hooks may reach inside the server's network (FR-046) |

## Migrations

Numbered from `0819`. Order: (1) Realm fields, nullable; (2) backfill
group defaults; (3) make group fields non-null; (4) create the five new
tables. No existing rows are rewritten; all steps are safe to run while
the server is up.
