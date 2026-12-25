# Data Model: Email-In Channel Posting

## ChannelInboundAddress (new, `zerver/models/streams.py`)

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm | denormalised; routing determines realm from this row (FR-007) |
| channel | OneToOne Stream | one per channel; CASCADE |
| email_token | CharField(32), unique, indexed | `secrets.token_hex(16)`; regenerated in place (FR-003) |
| enabled | Boolean, default True | per-channel gate (FR-012) |
| date_created / date_regenerated | DateTime | |

Transitions: created lazily → `enabled` ⇄ disabled → token regenerated (old token immediately unmatched; mail to it becomes unmatched-mail).

## MissedMessageEmailAddress (existing, reply token)

Already has user_profile, message, `email_token`, `timestamp`, `times_used`. Add no columns. Expiry is `timestamp + MISSED_MESSAGE_ADDRESS_TTL_DAYS`, a derived property. Validity also requires an active user with current channel access (FR-005).

## InboundEmailRecord (new, `zerver/models/email_in.py`)

| Field | Type | Notes |
|---|---|---|
| realm, channel | FK | |
| message_id_hash | CharField(64) | sha256 of Message-ID (or body if absent) |
| sender_address | EmailField | verified or claimed; see `verified` |
| user_profile | FK null | resolved sender |
| verified | Boolean | |
| outcome | Enum small int | posted, rejected_*, rate_limited, duplicate |
| received_at | DateTime | |
| raw_path | Char null | path in raw store; null after prune |
| raw_expires_at | DateTime indexed | retention timer (FR-027) |

Constraint: unique (channel, message_id_hash) → dedup (FR-013). No bodies or tokens stored.

## UnmatchedInboundEmail (new)

realm (FK, null), recipient_redacted, sender_address, subject, received_at, raw_path, expires_at. Admin/operator-only; disabled by `EMAIL_IN_RECORD_UNMATCHED`.

## Failure notice (not persisted)

Event payload on the `email_senders` queue: `{realm_id, to_address, reason_code, subject, received_at}`. Reason codes are fixed (see contracts/inbound-mail.md). Logged as audit entries.

## Audit

New `RealmAuditLog` event types: `CHANNEL_INBOUND_ADDRESS_ENABLED/DISABLED/REGENERATED`. Inbound posting outcomes go to `zulip.email_mirror` structured logs: sender, user id, channel id, outcome, timestamp (no tokens or body, FR-028).

## Settings (instance level)

`EMAIL_IN_ENABLED`, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID`, `MISSED_MESSAGE_ADDRESS_TTL_DAYS=30`, `EMAIL_IN_RAW_RETENTION_DAYS=7`, `EMAIL_IN_RECORD_UNMATCHED`, `RATE_LIMITING_MIRROR_SENDER_RULES`, `EMAIL_IN_MAX_REMOTE_IMAGE_BYTES`.
