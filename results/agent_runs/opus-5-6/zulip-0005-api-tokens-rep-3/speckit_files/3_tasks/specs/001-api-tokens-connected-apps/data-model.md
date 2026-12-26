# Phase 1 Data Model: API Tokens & Connected Apps

New models live in `zerver/models/api_tokens.py`. Reasons are in [research.md](research.md).

## Relationships

```text
UserProfile ──< APIToken >── UserProfile (requester, approver)
APIToken ──< APITokenSecret            at most one each: current, previous, pending
APIToken ──< APITokenChannel >── Stream
APIToken ──1 APITokenRotation ──< APITokenDelivery
APIToken ──< APITokenActivity          append-only
APIToken ──< APITokenUsage             kept 90 days
AppConnectionRequest ──> APIToken      issued token, or the token to expand
RealmAuditLog, Attachment ──> APIToken (nullable)
```

## APIToken

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm, CASCADE | |
| `user` | FK UserProfile, CASCADE | The token's user. Never changes. |
| `kind` | small int | `PERSONAL`, `BOT`, `CONNECTION` |
| `name` | char(60) | Stripped, non-empty, no control characters |
| `scopes` | text array | Non-empty subset of the catalog; checked in code |
| `is_channel_limited` | bool | See the invariant below |
| `created_at`, `expires_at` | datetime | `expires_at` is required |
| `last_used_at` | datetime, null | Written by the usage worker |
| `created_by` | FK UserProfile, null | Bot owner for bot tokens |
| `requester`, `approver` | FK UserProfile, null | Connections only; `approver` only if administrator-approved |
| `ended_at` | datetime, null | |
| `end_reason` | small int, null | `REVOKED`, `DISCONNECTED`, `EXPIRED`, `USER_DEACTIVATED`, `REQUESTER_DEACTIVATED`, `PASSWORD_CHANGED` |
| `reminder_7d_handled_at`, `reminder_1d_handled_at` | datetime, null | Reset if the expiry changes |

- **Live** means `ended_at IS NULL AND expires_at > now()`. Authentication always checks both; the job that sets `EXPIRED` is bookkeeping only.
- **Channel invariant**: `is_channel_limited` is authoritative. A limited token with no channels can access none. Deleting a channel removes its row and never clears the flag.
- **Administrator-approved** (`approver IS NOT NULL`): `is_channel_limited` cannot become false. If it has a message, channel or upload scope, it is limited (check constraint on the flag; non-empty at approval is checked in code). Later narrowing to an empty list is allowed.
- **Limits**: 50 live tokens per user, 10 per bot. An administrator-approved connection counts for its `requester`. Checked while holding a lock on the counted user's row.
- **Indexes**: partial on `user`, `requester`, and `expires_at`, each where `ended_at IS NULL`; and (`realm`, `id`).

## APITokenSecret

| Field | Type | Notes |
|---|---|---|
| `api_token` | FK, CASCADE | |
| `secret_hash` | char(64), unique | SHA-256 hex |
| `last_four` | char(4) | |
| `state` | small int | `CURRENT`, `PREVIOUS`, `PENDING` |
| `valid_until` | datetime, null | Set for `PREVIOUS`; never after the token's expiry |

Unique on (`api_token`, `state`). Rows are deleted when the token ends. Actions never leave more than two usable.

## APITokenChannel

`api_token` FK, `stream` FK (CASCADE), unique together. A row is a ceiling, not a grant: the user's current access is always checked too.

## APITokenRotation

| Field | Type | Notes |
|---|---|---|
| `api_token` | one-to-one, CASCADE | |
| `delivery_url` | text | `https`, ≤ 2,048 characters, no user info or fragment |
| `interval_days` | small int, null | 1–90. Null: address approved, automatic rotation off |
| `encrypted_signing_secret` | binary | |
| `next_rotation_at` | datetime, null, indexed | |
| `last_rotated_at`, `last_failure_at` | datetime, null | Shown as rotation status |

## APITokenDelivery

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, primary key | Sent as `delivery_id` |
| `api_token` | FK, CASCADE | |
| `keep_previous_hours` | small int | 24 for automatic; 0 or 24 for manual |
| `encrypted_secret` | binary, null | Cleared in every final state |
| `state` | small int | `WAITING`, `DELIVERED`, `FAILED`, `CANCELLED` |
| `attempts` | small int | At most 6 |
| `next_attempt_at`, `lease_until` | datetime, null | |
| `last_status_code` | small int, null | Response bodies are never stored |

Partial unique constraint: one `WAITING` delivery per token.

## AppConnectionRequest

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, primary key | In the connect link; not a secret |
| `realm` | FK, CASCADE | From the subdomain |
| `polling_secret_hash` | char(64) | |
| `verification_code` | char(8) | No easily confused characters |
| `version` | int | Starts at 1; +1 on every app update |
| `app_name` | char(60) | Always shown as plain text |
| `requested_scopes` | text array | |
| `requested_channels` | JSON, null | List of `{id}` or `{name}` as supplied; null means not limited |
| `requested_expires_at` | datetime, null | |
| `delivery_url`, `rotation_interval_days` | null | |
| `status` | small int | Below |
| `expires_at` | datetime | Deadline for the current status |
| `requester`, `decided_by` | FK UserProfile, null | |
| `approved_terms` | JSON, null | Exact scopes, channel IDs, expiry, address and interval approved |
| `expanding_token` | FK APIToken, null | Set for an expansion |
| `issued_token` | FK APIToken, null | |
| `end_detail` | small int, null | Why it expired or could not be issued |

### State transitions

| From | Event | To | Deadline |
|---|---|---|---|
| — | App creates it | `PENDING` | +24 hours |
| `PENDING` | App updates it | `PENDING`, new version | unchanged |
| `PENDING` | Eligible user connects | `APPROVED` | +24 hours |
| `PENDING` | User asks an administrator | `NEEDS_APPROVAL` | +7 days |
| `NEEDS_APPROVAL` | App updates it | `NEEDS_APPROVAL`, new version | unchanged |
| `NEEDS_APPROVAL` | Approver approves, or the requester now has the access and connects | `APPROVED` | +24 hours |
| `PENDING`, `NEEDS_APPROVAL` | Requester or approver declines | `DECLINED` | — |
| `APPROVED` | App claims; checks pass | `CLAIMED`, token issued | — |
| `APPROVED` | App claims; checks fail | `EXPIRED` | — |
| Any not final | Deadline passes | `EXPIRED` | — |

Every transition holds a row lock and compares `version`. The deadline is checked on read, so it does not depend on the job. For an expansion, approval applies the additions at once under the token's lock and moves straight to `CLAIMED`; later claims report the result and never a secret. If the token to expand has ended, the request is `EXPIRED`.

Requests no user acted on are deleted 7 days after expiry. Others are kept with the token history.

## APITokenActivity (append-only)

`realm`, `api_token` (null until issued), `connection_request` (null), `event_type`, `acting_user` (null for the system or the app), `event_time`, `ip_address` (null), `extra_data` JSON.

Event types: created, requested, request updated, asked for approval, approved, declined, claimed, renamed, scopes changed, channels changed, expiry changed, expanded, rotation settings changed, delivery address changed, rotated, delivery succeeded, delivery failed, delivery cancelled, test delivery, ended.

`extra_data` holds old and new values, including channel names at that time. Secrets are never included; delivery URLs are stored without their query string. No code path updates or deletes rows. Retention follows `RealmAuditLog`.

## APITokenUsage

`api_token`, `operation` (`METHOD /route-template`), `hour`, `event_time`, `ip_address`. Unique on (`api_token`, `operation`, `hour`); inserted with `ON CONFLICT DO NOTHING`. Deleted after 90 days.

## Changes to existing models

| Model | Change |
|---|---|
| `Realm` | `can_create_api_tokens_group` (default Members; administrators may change it), `can_approve_app_connections_group` (default Administrators; owners only), `max_api_token_lifetime_days` (null, 30, 90, 180 or 365). Neither group setting may be Everyone. |
| `RealmAuditLog` | `api_token` FK, null, `SET_NULL`, default from request context |
| `AbstractAttachment` | `api_token` FK, null, `SET_NULL`: the token that uploaded the file |

## Effects of other actions

| Action | Effect, in the same transaction |
|---|---|
| Deactivate a user or bot | End all tokens where they are the user or requester; expire their open requests |
| Change or reset a password | End all tokens whose user is that person (not their bots'); notify affected requesters |
| Reactivate a user | Nothing; ended tokens stay ended |
| Become a guest | Nothing stored; authentication refuses while they are a guest |
| Change a bot's owner | Turn off its tokens' automatic rotation and cancel waiting deliveries |
| Regenerate a Full access key | Nothing |
| Lower the maximum lifetime | Nothing stored; exceeding tokens are flagged when listed (`expires_at - created_at` over the maximum) |

"Ending" a token deletes its secrets, cancels its delivery, writes activity, and on commit notifies Tornado and web clients.
