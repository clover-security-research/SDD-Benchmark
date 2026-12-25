# Data Model: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-25

All models are Django models in the `zerver` app. Decisions are explained in
[research.md](research.md).

## New model: `ChannelInboundEmailAddress`

File: `zerver/models/streams.py`, next to `ChannelEmailAddress`.

| Field | Type | Notes |
| --- | --- | --- |
| `realm` | FK `Realm`, `CASCADE` | Denormalized from the channel, as in `ChannelEmailAddress`. |
| `channel` | `OneToOneField(Stream, CASCADE)` | Enforces FR-003: at most one address per channel. |
| `email_token` | `CharField(max_length=32, unique=True)` | `secrets.token_hex(16)`. Never serialized in stream objects or events. |
| `enabled` | `BooleanField(default=False)` | Per-channel switch (FR-002). |
| `date_created` | `DateTimeField(default=timezone_now)` | |
| `token_last_rotated` | `DateTimeField(default=timezone_now)` | Set on regenerate. |

Rules:

- No row means email-in was never enabled for the channel. The row is created
  on first enable.
- Disabling keeps the row and token, so re-enabling restores the same
  address. Regenerating replaces `email_token` in place (FR-007).
- Mail is accepted only when `settings.EMAIL_IN_ENABLED`, `enabled`, and
  `channel.deactivated is False` all hold.
- Address rendering: `EMAIL_GATEWAY_PATTERN % f"channel+{channel_id}+{email_token}"`.

State transitions:

```text
(no row) --enable--> enabled --disable--> disabled --enable--> enabled
enabled/disabled --regenerate--> same state, new token (old address dead)
channel archived --> not accepted (state kept)
```

## Changed model: `MissedMessageEmailAddress`

File: `zerver/models/scheduled_jobs.py`. No schema change.

- `email_token` now holds one of two shapes: `"mm"` + 32 hex (legacy and
  direct messages) or 32 hex with no prefix (email-in reply address for a
  channel message).
- `__str__` returns `reply+<token>@…` for the second shape and the current
  form for the first.
- Validity for the second shape: `timestamp + EMAIL_IN_REPLY_TOKEN_VALIDITY_DAYS`
  (FR-022).
- Rows whose message is a channel message are deleted when their user is
  deactivated; expired second-shape rows are deleted by a daily job.

## Changed model: `Realm`

File: `zerver/models/realms.py`.

| Field | Type | Notes |
| --- | --- | --- |
| `email_in_catch_all_channel` | FK `Stream`, `null=True`, `SET_NULL`, `related_name="+"` | Absent by default (FR-036). Follows `moderation_request_channel`. |

Rules: must be a channel in the same realm; cleared when that channel is
archived, as other realm channel settings are. Exposed as
`email_in_catch_all_channel_id` in realm data (`-1` when unset, matching the
existing convention).

## New model: `InboundEmailLog`

File: `zerver/models/inbound_email_logs.py`.

| Field | Type | Notes |
| --- | --- | --- |
| `realm` | FK `Realm`, `null=True`, `CASCADE` | Null when no organization could be determined. |
| `timestamp` | `DateTimeField(default=timezone_now, db_index=True)` | |
| `sender_address` | `CharField(max_length=320)` | `From` mailbox as claimed, truncated. Not trusted. |
| `sender_verified` | `BooleanField` | Result of sender verification. |
| `resolved_user` | FK `UserProfile`, `null=True`, `SET_NULL` | |
| `channel` | FK `Stream`, `null=True`, `SET_NULL` | Target, when a correct address selected one. |
| `address_kind` | `PositiveSmallIntegerField` | `CHANNEL`, `REPLY`, `UNMATCHED`. |
| `outcome` | `PositiveSmallIntegerField` | `POSTED`, `REFUSED`, `ROUTED_TO_CATCH_ALL`, `DUPLICATE`. |
| `reason` | `PositiveSmallIntegerField`, `null=True` | Closed set: unverified sender, no matching account, permission denied, disabled, too large, quota, malformed, rate limited, invalid address, expired reply address. |
| `notice_sent` | `BooleanField(default=False)` | Whether a non-delivery notice went out. |
| `dedup_key` | `CharField(max_length=64, null=True, db_index=True)` | SHA-256 hex; see research R15. |

Index: `(realm, timestamp)`.

Must never contain: subject, body, attachment names, routing tokens, reply
tokens, or full destination addresses (FR-043). Rows older than
`EMAIL_IN_LOG_RETENTION_DAYS` are deleted daily.

## Changed model: `RealmAuditLog` event types

File: `zerver/models/realm_audit_logs.py`. New `AuditLogEventType` values:
`CHANNEL_EMAIL_IN_ENABLED`, `CHANNEL_EMAIL_IN_DISABLED`,
`CHANNEL_EMAIL_IN_TOKEN_REGENERATED`. The catch-all setting uses the existing
`REALM_PROPERTY_CHANGED` handling. `extra_data` never includes a token.

## Non-persisted values

- **Sender verification result** (`zerver/lib/email_in/sender_verification.py`):
  frozen dataclass with `verified_from_domain: str | None` and `method`
  (`dkim`, `spf`, `trusted_authserv`, or none).
- **Queue event** (`email_mirror` queue): existing `rcpt_to`, `msg_base64`,
  plus optional `mail_from`, `peer`, `verified_from_domain`. Events without
  the new keys (queued before an upgrade, or from IMAP polling) are treated
  as unverified.
- **Resolved sender**: a `UserProfile` or `None`.

## Migrations

Three schema migrations in `zerver/migrations/`, each in the commit that
introduces the model or field: `ChannelInboundEmailAddress`,
`Realm.email_in_catch_all_channel`, `InboundEmailLog`. All are additive
(new tables, one nullable column), need no backfill, and are safe to run
while the server is up. `zerver/lib/export.py` table lists are updated in
the same commits: `ChannelInboundEmailAddress` and `InboundEmailLog` are not
exported; the realm field is exported and remapped like other realm channel
fields.

## Settings

| Setting | Default | Where |
| --- | --- | --- |
| `EMAIL_IN_ENABLED` | `False` | `default_settings.py`, `prod_settings_template.py` |
| `EMAIL_IN_TRUSTED_AUTHSERV_ID` | `None` | same |
| `EMAIL_IN_REPLY_TOKEN_VALIDITY_DAYS` | `90` | `default_settings.py` |
| `EMAIL_IN_MAX_MESSAGE_SIZE_MIB` | `25` | `default_settings.py` |
| `EMAIL_IN_MAX_REMOTE_IMAGES` | `20` | `default_settings.py` |
| `EMAIL_IN_LOG_RETENTION_DAYS` | `90` | `default_settings.py` |
| `RATE_LIMITING_EMAIL_IN_USER_RULES`, `…_CHANNEL_RULES`, `…_NOTICE_ADDRESS_RULES`, `…_NOTICE_REALM_RULES` | lists of `(seconds, count)` | `computed_settings.py` |
