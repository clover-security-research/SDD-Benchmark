# Data Model: API Tokens & Connected Apps

New module `zerver/models/api_tokens.py`; `Realm` gains three fields. All new tables are in the `zerver` app.

## APIToken
| Field | Type | Notes |
|---|---|---|
| id | AutoField | |
| realm | FK Realm | denormalized for admin queries |
| user | FK UserProfile | the identity requests run as (human or bot); the "token's user" |
| requester | FK UserProfile, null | set for connections where requester ≠ user |
| approver | FK UserProfile, null | set when approved by an approver |
| kind | SmallInt enum | PERSONAL=1, BOT=2, CONNECTION=3 |
| name | Varchar(60) | renameable; app name for connections |
| scopes | ArrayField(Varchar) | subset of the scope catalog |
| stream_ids | ArrayField(Integer), null | null = no channel limit; empty list is invalid |
| secret_hash | Varchar(64), unique | SHA-256 hex of the `zt_…` secret |
| secret_last_four | Varchar(4) | display only |
| previous_secret_hash | Varchar(64), null, indexed | valid until `previous_secret_expires` |
| previous_secret_expires | DateTime, null | |
| expires_at | DateTime, null | capped by realm max lifetime (FR-013) |
| created_at / last_used_at | DateTime | `last_used_at` throttled to 1/min |
| rotation_interval_days | SmallInt, null | 1–90 |
| next_rotation_at | DateTime, null, indexed | |
| hook_url | Varchar(2048), blank | https only; effective only once user-approved (FR-031) |
| hook_signing_secret | Varchar, blank | shown once; server-only afterwards |
| hook_next_attempt_at / hook_attempts / hook_pending_payload_id | | retry bookkeeping (payload regenerated from token id; no secret stored) |
| reminder_7d_sent_at / reminder_1d_sent_at | DateTime, null | one reminder per threshold |
| revoked_at | DateTime, null | set on revoke; purged after 30 days |

Constraints/indexes: unique `secret_hash`; index `(user, revoked_at)`; index `(realm, revoked_at)`; index
`next_rotation_at` where not null. Active-token limit (50 human / 10 bot) is enforced in `actions/api_tokens.py`
inside a transaction that locks the user row (avoids racing creates).

State: *active* → (*rotated*: secret replaced, previous valid 24 h) → *expired* (derived) | *revoked* | *deleted*
(disconnect). A token is usable iff `revoked_at IS NULL`, not expired, user and realm active (bot owner active for
bots), feature switch on, and the presented hash equals `secret_hash` or an unexpired `previous_secret_hash`.

## APITokenConnectionRequest
| Field | Type | Notes |
|---|---|---|
| id | AutoField; `public_id` unique random url-safe string used in links | |
| realm | FK Realm | |
| app_name | Varchar(60) | |
| scopes / stream_ids / expires_at / hook_url | as token | latest version shown to everyone (FR-021) |
| poll_secret_hash | Varchar(64) | app presents the poll secret; never stored in clear |
| requester | FK UserProfile, null | set when a user opens/submits |
| approver | FK UserProfile, null | |
| extends_token | FK APIToken, null | FR-027 |
| status | enum | PENDING, NEEDS_APPROVAL, APPROVED, DECLINED, CLAIMED, EXPIRED |
| created_at / decided_at / claimed_at | DateTime | |
| token | FK APIToken, null | resulting token |
| override_expires_at | DateTime, null | approver override |

Transitions: PENDING → NEEDS_APPROVAL (requester submits) → APPROVED | DECLINED; PENDING → APPROVED (self-approval);
PENDING/NEEDS_APPROVAL → EXPIRED after 24 h from `created_at` (evaluated lazily and by cron); APPROVED → CLAIMED (once;
allowed after 24 h). Edits by the app only in PENDING/NEEDS_APPROVAL. All transitions use `select_for_update`.

## APITokenEvent
| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | |
| realm | FK Realm | |
| token | FK APIToken, null (SET_NULL) | survives disconnect |
| token_name / app_name | Varchar | denormalized |
| token_user | FK UserProfile | for the user-profile admin view |
| event_type | enum | CREATED, REQUESTED, APPROVED, DECLINED, CLAIMED, SCOPES_CHANGED, ROTATED, HOOK_DELIVERED, HOOK_FAILED, REVOKED, USED |
| acting_user | FK UserProfile, null | |
| ip_address / endpoint | GenericIP / Varchar | for USED samples |
| extra_data | JSONField | status codes etc. (never a secret) |
| created_at | DateTime, indexed | purged after 90 days |

## Realm additions
- `can_create_api_tokens_group` → UserGroup (default `role:members`; guests refused in code)
- `can_approve_app_connections_group` → UserGroup (default `role:administrators`)
- `api_token_max_lifetime_days` → PositiveSmallInteger, null (None, 30, 90, 180, 365)

## Scope catalog (constants, not a table)
`messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`,
`users:manage`, `organization:manage`, `uploads:read`; the Full access key conceptually holds all (see
[contracts/scope-catalog.md](./contracts/scope-catalog.md)).

## Validation rules (from FR)
Name ≤ 60 chars; scopes non-empty subset of catalog; channels (if given) non-empty and accessible to the user at
create/edit (FR-015); `expires_at` capped to max lifetime, and set to the maximum when absent (FR-013); rotation interval
1–90 and requires a hook (research R8); hook https only; guests cannot own personal/connection tokens; bot tokens created
by the bot's owner and bounded by the bot's own permissions.
