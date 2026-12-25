# Data Model: Email-In Channel Posting

## ChannelInboundEmailAddress (new, `zerver/models/streams.py`)

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm (CASCADE) | owning realm; fixes realm resolution (FR-009) |
| channel | OneToOne Stream (CASCADE) | one address per channel |
| email_token | CharField(32), unique, indexed | `ci` + 30 hex via `secrets`; routing secret only (FR-004) |
| enabled | Boolean, default True | FR-003 |
| date_created / date_regenerated | DateTime | regeneration history (last regeneration) |

Rules: created lazily on first view/regeneration; regenerate replaces `email_token` in place (old token stops resolving immediately); archived channel ⇒ treated as disabled (mirrors `ChannelEmailAddress.deactivated`). Lookups join `channel` and `realm`.

## MissedMessageEmailAddress (altered, `zerver/models/scheduled_jobs.py`)

Adds `expires_at` DateTime (indexed; default now + `MISSED_MESSAGE_EMAIL_ADDRESS_LIFETIME_DAYS`) and `max_uses` PositiveSmallInteger (default 5). Existing rows: `expires_at = timestamp + 30 days`. Valid iff `now < expires_at` and `times_used < max_uses` and user active and channel access still holds (FR-015).

## EmailInboundAuditRecord (new, `zerver/models/email_inbound.py`)

| Field | Type | Notes |
|---|---|---|
| id | BigAuto | |
| timestamp | DateTime, indexed | |
| realm | FK Realm, null, SET_NULL | null if address unresolved |
| sender_address | EmailField(254) | as claimed in `From` (lower-cased) |
| resolved_user | FK UserProfile, null, SET_NULL | only after authentication + match |
| channel | FK Stream, null, SET_NULL | target channel if any |
| address_kind | Char choices | `channel`, `reply`, `legacy_channel`, `unknown` |
| outcome | Char choices | `posted`, `refused`, `error_email_sent`, `error_email_suppressed`, `duplicate` |
| reason | Char choices | `ok`, `unauthenticated`, `unknown_sender`, `inactive_sender`, `no_permission`, `channel_disabled`, `feature_disabled`, `unknown_address`, `expired_address`, `too_large`, `malformed`, `rate_limited`, `automatic_mail` |
| dedupe_key | Char(64), null, unique | set only for `posted` rows (FR-013) |
| message_id | BigInt, null | posted Zulip message id |
| raw_mail_path | Char, null | operator-only file reference |

Indexes: `(realm, timestamp)`, `(sender_address, timestamp)`. No body/attachment content stored (FR-031). Rows older than retention are purged.

## Non-persistent entities

- **Inbound email**: parsed `EmailMessage` plus `AuthenticationEvidence(authserv_id, dmarc/dkim/spf results, aligned_domain)`.
- **Resolved sender**: `UserProfile` in target realm.
- **Remote image reference**: queue event `{type: "email_remote_images", message_id, urls[≤5]}`; result = stored upload or untouched link.

## State transitions

Channel address: `absent → enabled ↔ disabled`; `regenerate` changes token (stays in current enabled state); channel archive ⇒ not accepted.
Reply address: `valid → (expired | exhausted | user inactive | access lost) = unusable`.
