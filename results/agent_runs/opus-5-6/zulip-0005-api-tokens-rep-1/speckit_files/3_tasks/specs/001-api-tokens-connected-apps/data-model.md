# Data Model: API Tokens & Connected Apps

New models are in `zerver/models/api_tokens.py`. All primary keys are `BigAutoField` except where noted. Reasons for these choices are in [research.md](research.md).

## APIToken

One credential. Never deleted by application code: revocation sets fields.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm, cascade | |
| `user_profile` | FK UserProfile, cascade | The token's user |
| `name` | Char(60) | 1–60 after trimming; no control characters |
| `kind` | SmallInt | 1 personal, 2 bot, 3 connection |
| `scopes` | Array of Char | Non-empty, no duplicates, all in the catalog |
| `is_channel_limited` | Boolean | False: no limit. True: only the listed channels, possibly none |
| `created_by` | FK UserProfile, null | Differs from `user_profile` for bot tokens |
| `requester` | FK UserProfile, null | Connections only |
| `approver` | FK UserProfile, null | Set only when approver-backed; then equals `user_profile` |
| `created_at`, `expires_at` | DateTime | `expires_at` is required |
| `last_used_at` | DateTime, null | Updated at most once a minute |
| `revoked_at` | DateTime, null | |
| `revoked_by` | FK UserProfile, null | Null when done by the system |
| `revocation_reason` | SmallInt, null | revoked, user deactivated, password changed, requester deactivated |
| `rotation_interval_days` | SmallInt, null | 1–90; null is off |
| `hook_url` | Text, null | `https`, no credentials in the URL |
| `signing_secret_encrypted` | Binary, null | Replaced whenever `hook_url` changes |
| `next_rotation_at` | DateTime, null | |
| `reminders_sent` | SmallInt | Bit flags for 7 days and 1 day; cleared when expiry changes |

**Constraints**: `hook_url` is present if `rotation_interval_days` is; connections and only connections have a requester.

**Indexes**: (`user_profile`) and (`requester`) where not revoked; (`realm`, `kind`); (`next_rotation_at`) and (`expires_at`) where not revoked.

**Active** means `revoked_at` is null and `expires_at` is in the future. Expiry is computed, never stored as a state.

### APITokenChannel

`api_token` FK, `channel` FK Stream (both cascade), unique together. Rows are used only when `is_channel_limited`. A join table follows the channel through renames, and an empty list stays distinct from "no limit" through the flag (FR-020).

## APITokenSecret

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK, cascade | |
| `state` | SmallInt | 1 current, 2 previous, 3 pending |
| `secret_hash` | Binary(32), unique | SHA-256 |
| `last_four` | Char(4) | |
| `valid_until` | DateTime, null | Set for `previous` |
| `created_at` | DateTime | |

Unique on (`api_token`, `state`), so there can be only one previous secret (FR-041). Rows are deleted when a secret stops being valid, and all of them on revocation.

A secret authenticates if its row exists, `valid_until` is null or in the future, the token is active, the user and realm are active, the realm matches the request, and `API_TOKENS_ENABLED` is on.

## APITokenDelivery

An outstanding delivery; at most one per token.

| Field | Type | Notes |
|---|---|---|
| `api_token` | OneToOne, cascade | |
| `secret_encrypted` | Binary | The only recoverable copy, erased with the row |
| `previous_valid_until` | DateTime, null | Fixed on creation, so retries are identical |
| `failed_attempts` | SmallInt | 0–6 |
| `next_attempt_at` | DateTime | Also used as the worker's lease |
| `discard_on_failure` | Boolean | False for a manual rotation whose secret a person already holds |
| `end_previous` | Boolean | Drop the previous secret on success |

The row is deleted on success, on final failure, and on revocation. The outcome stays in the activity log.

## ConnectionRequest

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, primary key | Random; used in the connect link |
| `realm` | FK, cascade | |
| `poll_secret_hash` | Binary(32) | |
| `version` | Integer | Starts at 1; +1 on each app update |
| `app_name` | Char(60) | Same validation as a token name; unverified |
| `scopes` | Array of Char | |
| `requested_channels` | JSON, null | Names or IDs exactly as supplied. Null means none given |
| `requested_expires_at` | DateTime, null | |
| `rotation_interval_days`, `hook_url` | | As on APIToken |
| `origin_ip` | GenericIPAddress | |
| `status` | SmallInt | See below |
| `created_at`, `expires_at` | DateTime | |
| `submitted_snapshot` | JSON, null | Contents when an administrator was asked, for highlighting changes |
| `requester` | FK UserProfile, null | Set by **Connect** or **Ask an administrator** |
| `decided_by`, `decided_at` | FK / DateTime, null | |
| `approved_user` | FK UserProfile, null | Becomes the token's user |
| `approved_channel_ids` | Array of Int, null | Null means no limit |
| `approved_expires_at` | DateTime, null | |
| `extends` | FK APIToken, null | For additional access |
| `issued_token` | FK APIToken, null | Set on claim |

It never holds a token secret.

### Status

```text
                     Connect (within own access)
 pending ───────────────────────────────────────────► approved ──claim──► claimed
    │                                                   ▲  │
    └─Ask an administrator─► needs approval ──Approve───┘  └─24 h, or voided─► expired
 pending / needs approval ──Decline──► declined
 pending ──24 h──► expired      needs approval ──7 days from asking──► expired
```

- The app may update only in `pending` and `needs approval`.
- `declined`, `claimed` and `expired` are final.
- Every read treats a request past `expires_at` as expired; the worker updates the stored status later.
- An approved extension goes straight to `claimed`: the scopes are added at approval and there is no secret to hand over.
- Each transition locks the row and checks the current status, so the first decision wins.

## APITokenActivity

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK, cascade | |
| `event_type` | SmallInt | created, requested, approved, claimed, renamed, scopes changed, channels changed, expiry changed, hook changed, rotation settings changed, rotated, delivery succeeded, delivery failed, test delivery, revoked, used |
| `acting_user` | FK UserProfile, null | Null for the system |
| `event_time` | DateTime | |
| `ip_address` | GenericIPAddress, null | |
| `endpoint` | Char(200), null | Method and route pattern, `used` only |
| `hour` | DateTime, null | `used` only |
| `extra_data` | JSON | Old and new values; delivery status or failure reason. Never a secret or response body |

Unique on (`api_token`, `endpoint`, `ip_address`, `hour`) where `event_type` is `used`. Index on (`api_token`, `event_time`). `used` rows are deleted after 90 days; all others are kept.

Requests made before a token exists are written as activity when it is claimed, from the `ConnectionRequest` fields.

## Changes to existing models

| Model | Change |
|---|---|
| `Realm` | `can_create_api_tokens_group` (default Members), `can_approve_app_connections_group` (default Administrators), `max_api_token_lifetime_days` (null) |
| `RealmAuditLog` | `acting_api_token_id` BigInteger, null, default from the token context |
| `AuditLogEventType` | `API_TOKEN_CREATED`, `_SCOPES_CHANGED`, `_CHANNELS_CHANGED`, `_EXPIRY_CHANGED`, `_HOOK_CHANGED`, `_ROTATED`, `_REVOKED`, `APP_CONNECTION_APPROVED`, in an unused range (1101–1108) |

## Validation rules

| Rule | Applies to | Source |
|---|---|---|
| Active tokens ≤ 50 per human, ≤ 10 per bot. Approver-backed connections count for the requester. Approved but unclaimed requests count | Create, approve; checked with the counted user's row locked | FR-011 |
| Expiry is in the future and at most `max_api_token_lifetime_days` from now | Create, approve, change of expiry | FR-012 |
| Default expiry: 90 days, or 365 for connections, or the maximum if shorter | Create, approve | Assumptions |
| Each channel added is accessible to the token's user | Create, approve, edit | FR-018 |
| Approver-backed with any `messages:*`, `channels:*` or `uploads:read` scope must be channel-limited | Approve; also prevents removing the limit later | FR-037, FR-020 |
| The approver holds all requested access now | Approve | FR-035 |

**Holding a scope** means, for this check: any non-guest holds `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `users:read` and `uploads:read`, subject to channel access. `channels:manage` requires permission to create a channel of some type or to administer each named channel. `users:manage` and `organization:manage` require being an administrator. This decides only who may approve; each request made with the token is still checked in full.

## Who can do what to a token

| Action | Token's user / bot owner | Requester (approver-backed) | Administrator |
|---|---|---|---|
| View, including activity | Yes | Yes | Yes |
| Rename | Yes | Yes | No |
| Remove channels, shorten expiry | Yes | Yes | No |
| Add channels, extend expiry | Yes | No | No |
| Remove the channel limit | Yes, confirmed; never if approver-backed | No | No |
| Change rotation or hook, test delivery | Yes | No | No |
| Rotate | Yes, sees the secret | Only to the existing hook | No |
| Revoke or disconnect | Yes | Yes | Yes |

An ordinary connection's requester is also its token's user, so the first column applies.

## What ends a token

| Event | Effect |
|---|---|
| User deactivated (any path) | Their tokens and their bots' tokens are revoked; approvals not yet claimed are voided; requesters of affected approver-backed connections are told |
| User changes or resets their password | Same, for the user's own tokens; bot tokens are unaffected |
| Requester deactivated | Their approver-backed connections are revoked unless the administrator chose to keep them; the token's user is told about those kept |
| User reactivated | Nothing is restored |
| Full access key regenerated | No effect |
| `API_TOKENS_ENABLED` off | Tokens refused and rotation paused; nothing is changed in the database |

## Migrations

1. Create the new tables.
2. Add the realm columns, group columns nullable.
3. Set the group defaults, in batches, `atomic = False`.
4. Make the group columns non-null.
5. Add `RealmAuditLog.acting_api_token_id`, nullable, with no index or constraint, so the table isn't scanned.
