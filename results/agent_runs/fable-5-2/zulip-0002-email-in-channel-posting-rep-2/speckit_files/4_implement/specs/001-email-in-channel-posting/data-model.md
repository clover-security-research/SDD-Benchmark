# Data Model: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-25

All models are Django models in the `zerver` app. Migrations continue from
`0818`; each schema change is its own migration and follows
`docs/subsystems/schema-migrations.md`. Decisions are justified in
[research.md](research.md).

## Changed: `Stream` (`zerver/models/streams.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `email_in_enabled` | `BooleanField` | `False` | FR-008. Mail to the channel's new-form address posts only when true. |
| `email_in_accept_unverified_senders` | `BooleanField` | `False` | FR-013. When true, unattributed mail posts under the gateway identity. |

- Both are included in channel objects sent to clients (they are not
  secret) and are changed through `PATCH /streams/{stream_id}` by users who
  may administer the channel.
- Changes are recorded in `RealmAuditLog` as channel property changes and
  sent as `stream`/`update` events.
- No token or address is stored on `Stream`.

## New: `ChannelInboundEmailAddress` (`zerver/models/streams.py`)

The secret half of a channel's inbound address.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, cascade | Denormalised for realm-scoped queries and deletion. |
| `channel` | `OneToOneField(Stream)`, cascade | One address per channel. |
| `token` | `CharField(max_length=32)`, unique | `secrets.token_hex(16)`; FR-002. |
| `date_created` | `DateTimeField` | Set again on regeneration. |

- Created lazily on first enable or first address request (R2).
- **Resolve** `(channel_id, token)` → row, only when the row's channel id
  equals the id in the address and tokens compare equal in constant time;
  every other case is "unknown address" (FR-003).
- **Regenerate**: replace `token` and `date_created` in place; the old token
  stops resolving at commit (FR-005). Recorded in `RealmAuditLog` without
  the token value.
- Never serialised into channel objects, events or exports.

## Changed: `Realm` (`zerver/models/realms.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `email_in_catch_all_channel` | FK `Stream`, null, `SET_NULL`, `related_name="+"` | `None` | FR-033. Null means catch-all is off. |

- Set through `PATCH /realm` (administrators only), following the pattern
  of the existing channel-valued realm settings; `-1` clears it.
- Validation: the channel must belong to the realm and not be archived.
  Archiving the channel clears the setting.

## Reused: `MissedMessageEmailAddress` (`zerver/models/scheduled_jobs.py`)

No schema change. It is the **Reply address** entity.

- Token: `"mm" + secrets.token_hex(16)`, unique (FR-020).
- Rendering: `reply+<token>` for channel-message notifications when the
  feature is on; the existing bare form otherwise (FR-019, FR-025).
- **Revocation** deletes rows: all rows of a user on self-service reset
  (FR-024), on administrator revocation and on deactivation (FR-023). Rows
  also disappear when the message is deleted (existing cascade).
- State: *usable* → *deleted*. There is no expiry by age.

## New: `InboundEmailLog` (`zerver/models/` — new module `inbound_email.py`)

One row per processing outcome (FR-045).

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, null, cascade | Null when no organisation could be determined. |
| `timestamp` | `DateTimeField`, indexed | |
| `address_kind` | `PositiveSmallIntegerField` | channel, reply, catch-all, unknown. |
| `claimed_sender` | `CharField(max_length=320)` | The `From` address as received; empty if unparseable. |
| `auth_outcome` | `PositiveSmallIntegerField` | authenticated, failed, none, not trusted. |
| `resolved_user` | FK `UserProfile`, null, `SET_NULL` | Attributed or reply-token user. |
| `channel` | FK `Stream`, null, `SET_NULL` | Target, when resolved. |
| `result` | `PositiveSmallIntegerField` | See below. |
| `notice_sent` | `BooleanField` | Whether a failure notice was sent. |
| `token_prefix` | `CharField(max_length=6)` | First six characters only (FR-046). |
| `dedup_key` | `CharField(max_length=64)`, null | SHA-256 hex; R13. |
| `message` | FK `Message`, null, `SET_NULL` | The posted message, if any. |

`result` values: posted as user; posted as gateway (unverified); posted to
catch-all; refused — unknown address; refused — email-in disabled;
refused — not attributed; refused — permission; refused — too large;
refused — malformed or empty; refused — automated or loop; refused —
rate limited; duplicate.

- Constraint: unique `(channel, dedup_key)` where `result` is one of the
  three "posted" values (FR-018).
- Index: `(realm, timestamp)`.
- Never holds subject, body, attachment data or a complete token (FR-046).
- Rows older than `EMAIL_IN_LOG_RETENTION_DAYS` are deleted by the daily
  cleanup command.

## New: `InboundRawEmail` (same module)

| Field | Type | Notes |
|---|---|---|
| `log` | `OneToOneField(InboundEmailLog)`, cascade | |
| `content` | `BinaryField` | Raw RFC 5322 bytes as received. |
| `timestamp` | `DateTimeField`, indexed | |

- Written only when `EMAIL_IN_RAW_EMAIL_RETENTION_DAYS > 0`.
- Deleted by the daily cleanup command once older than that setting
  (FR-047). No API, event, admin page or export reads it.

## Not stored

- **Gateway identity**: the existing `EMAIL_GATEWAY_BOT` system bot.
- **Inbound email**: transient in the `email_mirror` queue event, which
  gains `peer` and `mail_from` fields taken from the SMTP session and
  envelope (both absent for IMAP polling).
- **Rate-limit state**: Redis, through `RateLimitedObject`.

## Server settings (`zproject/default_settings.py`)

| Setting | Default | Purpose |
|---|---|---|
| `EMAIL_IN_ENABLED` | `False` | FR-007 server switch. |
| `EMAIL_IN_TRUSTED_RELAY_NETWORKS` | `[]` | CIDR list of relays whose `Authentication-Results` are honoured. |
| `EMAIL_IN_TRUSTED_AUTHSERV_IDS` | `[]` | authserv-ids honoured. |
| `EMAIL_IN_TRUST_POLLED_MAILBOX` | `False` | Honour those authserv-ids for mail fetched by IMAP polling. |
| `EMAIL_IN_REALM_DOMAIN_PATTERN` | `None` | Recipient-domain pattern naming a realm, for catch-all. |
| `EMAIL_IN_RAW_EMAIL_RETENTION_DAYS` | `7` | `0` disables raw storage. |
| `EMAIL_IN_LOG_RETENTION_DAYS` | `90` | Log row retention. |

Rate-limit rules are added to `DEFAULT_RATE_LIMITING_RULES` (research R12).

## Export and import

`ChannelInboundEmailAddress`, `InboundEmailLog` and `InboundRawEmail` are
excluded from realm export, as `ChannelEmailAddress` is. On import,
`Realm.email_in_catch_all_channel` is remapped with the other
channel-valued realm fields; the two `Stream` booleans are imported as-is,
and addresses are regenerated lazily.
